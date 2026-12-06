/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

uint32_t r_lld_cca_con_end(void);

typedef uint16_t __attribute__((__may_alias__)) cca_u16;
typedef uint32_t __attribute__((__may_alias__)) cca_u32;

typedef uint32_t (*cca_word_callback)(uint32_t);
typedef uint32_t (*cca_entry_callback)(void *);

static uint8_t cca_load8(uintptr_t addr)
{
    return *(volatile unsigned char *)addr;
}

static uint16_t cca_load16(uintptr_t addr)
{
    return *(volatile cca_u16 *)addr;
}

static uint32_t cca_load32(uintptr_t addr)
{
    return *(volatile cca_u32 *)addr;
}

static void cca_store8(uintptr_t addr, uint8_t value)
{
    *(volatile unsigned char *)addr = value;
}

static void cca_store16(uintptr_t addr, uint16_t value)
{
    *(volatile cca_u16 *)addr = value;
}

static uintptr_t cca_current(void)
{
    return cca_load32((uintptr_t)&p_lld_cca);
}

/* Some paths return the incoming a0 unchanged. Forward it to the C body
   before a compiler-generated prologue can reuse the register. */
__asm__(
    ".pushsection .text.r_lld_cca_con_end,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl r_lld_cca_con_end\n"
    ".type r_lld_cca_con_end, @function\n"
    "r_lld_cca_con_end:\n"
    "    tail cca_con_end_body\n"
    ".size r_lld_cca_con_end, .-r_lld_cca_con_end\n"
    ".popsection\n"
);

static uint32_t cca_con_end_body(uint32_t result)
    __asm__("cca_con_end_body") __attribute__((__used__, __noinline__));

static uint32_t cca_con_end_body(uint32_t result)
{
    uintptr_t env = cca_current();
    uint8_t index = cca_load8(env + 8u);
    uintptr_t table = cca_load32(env + 40u);
    uint16_t pending = cca_load16(env + 22u);
    uintptr_t entry = table + 12u * index;

    if (pending != 0u) {
        uint8_t slot = cca_load8(env + 13u);
        result = ((cca_word_callback)r_plf_funcs_p[47])(1024u);
        env = cca_current();
        cca_store16((uintptr_t)result + 90u * slot + 32u, pending);
        cca_store16(env + 22u, 0u);
    }

    if ((cca_load8(entry) & 0x10u) != 0u) {
        result = ((cca_word_callback)r_ip_funcs_p[606])(0u);
        cca_store8(entry, (uint8_t)(cca_load8(entry) & ~0x10u));
    }

    uint16_t control = cca_load16(cca_current() + 4u);
    if ((control & 0x10u) != 0u)
        return result;

    uint8_t flags = cca_load8(entry);
    if ((control & 0x02u) != 0u && (flags & 0x20u) != 0u) {
        result = ((cca_word_callback)r_ip_funcs_p[607])(0u);
        cca_store8(entry, (uint8_t)(cca_load8(entry) & ~0x20u));
        return result;
    }

    if ((flags & 0x08u) != 0u)
        return result;

    if ((control & 0x01u) != 0u)
        result = ((cca_entry_callback)r_ip_funcs_p[614])((void *)entry);

    flags = cca_load8(entry);
    if ((flags & 0x02u) != 0u) {
        cca_store8(entry, (uint8_t)((flags & ~0x01u) | 0x08u));
        cca_store8(entry + 8u, (uint8_t)(cca_load8(entry + 8u) + 1u));
    }

    if ((cca_load16(cca_current() + 4u) & 0x04u) != 0u)
        return ((cca_entry_callback)r_ip_funcs_p[616])((void *)entry);

    return result;
}
