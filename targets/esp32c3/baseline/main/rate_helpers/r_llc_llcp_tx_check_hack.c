/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t llc_env[];
extern uint8_t llc_enc_state[];
extern uint8_t llcp_pdu_handler[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

static uint16_t load16(uintptr_t addr)
{
    return *(const volatile u16_alias *)addr;
}

static uint32_t load32(uintptr_t addr)
{
    return *(const volatile u32_alias *)addr;
}

static uint8_t load8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static void store16(uintptr_t addr, uint16_t value)
{
    *(volatile u16_alias *)addr = value;
}

typedef uint32_t (*alloc_fn)(void);
typedef void (*assert_fn)(const char *, const char *, uint32_t);
typedef void *(*buffer_fn)(uint32_t);
typedef uint32_t (*submit_fn)(uint32_t, uint32_t);
typedef uint32_t (*release_fn)(uint32_t);
typedef void (*extract_fn)(void *, void *);
typedef uint32_t (*push_fn)(void *, void *);

uint32_t r_llc_llcp_tx_check_hack(uint32_t link_id)
{
    const uintptr_t env = load32((uintptr_t)llc_env + (link_id << 2));
    if (load16(env + 66) & 2u)
        return link_id;

    const uintptr_t enc = (uintptr_t)llc_enc_state;
    const uint16_t pending = load16(enc + 2);
    uintptr_t node = load32(env + 40);
    const uint32_t mask = UINT32_C(1) << (link_id & 31u);
    const int restricted = (pending & mask) != 0;
    int at_head = 1;

    for (; node != 0; node = load32(node))
    {
        uint32_t opcode = load8(node + 9);
        unsigned state = (load8(env + 68) >> 2) & 3u;
        unsigned permissions =
            load8((uintptr_t)llcp_pdu_handler + 12u * opcode + 10u);
        unsigned bit = state == 1u ? 2u : state == 2u ? 1u : state;

        if (((permissions >> bit) & 1u) &&
            (!restricted || opcode == 6u))
        {
            if (restricted)
                store16(enc + 2, (uint16_t)(pending & ~mask));

            uint32_t desc =
                ((alloc_fn)(uintptr_t)r_ip_funcs_p[244 / 4])();
            if (desc == 0)
                ((assert_fn)(uintptr_t)r_plf_funcs_p[8 / 4])(0, "llc_llcp.c", 933);

            uint8_t length = load8(node + 8);
            void *dst = ((buffer_fn)(uintptr_t)r_plf_funcs_p[188 / 4])(
                load16((uintptr_t)desc + 4));
            memcpy(dst, (const void *)(node + 9), length);

            *(volatile uint8_t *)((uintptr_t)desc + 6) = load8(node + 8);
            store16(env + 66, (uint16_t)(load16(env + 66) | 2u));

            uint32_t status =
                ((submit_fn)(uintptr_t)r_ip_funcs_p[872 / 4])(link_id, desc);
            if (status != 0)
                return ((release_fn)(uintptr_t)r_ip_funcs_p[248 / 4])(
                    load16((uintptr_t)desc + 4));

            if (at_head)
                return status;

            void *list = (void *)(env + 40);
            ((extract_fn)(uintptr_t)r_modules_funcs_p[28 / 4])(
                list, (void *)node);
            return ((push_fn)(uintptr_t)r_modules_funcs_p[76 / 4])(
                list, (void *)node);
        }

        at_head = 0;
    }

    return (uint32_t)enc;
}
