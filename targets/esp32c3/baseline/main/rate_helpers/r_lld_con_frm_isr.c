/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern uint8_t g_event_empty[];
extern uint8_t rwip_priority[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

/* The relocation addresses the configuration object itself, not a pointer
   stored in its first word. */
extern uint8_t sdk_cfg_priv_opts_bytes[] __asm__("sdk_cfg_priv_opts");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t load8(uintptr_t addr)
{
    return *(volatile uint8_t *)addr;
}

static inline uint16_t load16(uintptr_t addr)
{
    return *(volatile alias_u16 *)addr;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(volatile alias_u32 *)addr;
}

static inline void store8(uintptr_t addr, uint8_t value)
{
    *(volatile uint8_t *)addr = value;
}

static inline void store16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static inline void store32(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

static inline uintptr_t exchange_memory_base(void)
{
    return ((uintptr_t (*)(uint32_t))r_plf_funcs_p[188 / 4])(1024);
}

uint32_t r_lld_con_frm_isr(uint32_t link_id, uint32_t unused,
                           uint32_t raise_priority)
{
    (void)unused;

    uintptr_t env = load32((uintptr_t)lld_con_env + 4u * link_id);

    if (env == 0) {
        return ((uint32_t (*)(uint32_t, const char *, uint32_t))
                r_plf_funcs_p[8 / 4])(0, "lld_con.c", 0xd7c);
    }

    ((void (*)(void *, uint32_t))r_ip_funcs_p[1720 / 4])((void *)env, 1);

    if (load8(env + 143u) == 2u) {
        uint32_t reason = (load16(env + 132u) & 0x80u) ? 61u : 22u;
        return ((uint32_t (*)(uint32_t, uint32_t, uint32_t))
                r_ip_funcs_p[800 / 4])(link_id, 1, reason);
    }

    uint32_t time = ((uint32_t (*)(void))r_ip_funcs_p[612 / 4])();

    if (load8((uintptr_t)sdk_cfg_priv_opts_bytes + 64u) != 0) {
        uint32_t offset = 90u * link_id;
        uintptr_t base = exchange_memory_base();
        uint16_t status = load16(base + offset + 86u);

        base = exchange_memory_base();
        uint16_t control = load16(base + offset + 24u);
        uint8_t empty_bit = (uint8_t)((control >> 14) & 1u);
        uintptr_t empty_addr = (uintptr_t)g_event_empty + link_id;

        if (load8(empty_addr) == 1u && (status >> 8) == 0u &&
            empty_bit == 0u) {
            base = exchange_memory_base();
            control = load16(base + offset + 24u);
            base = exchange_memory_base();
            store16(base + offset + 24u, (uint16_t)(control | 0x4000u));
        } else {
            store8(empty_addr, empty_bit);
        }
    }

    uint16_t flags = load16(env + 132u);
    uint32_t priority_index = 5u;
    if ((flags & 6u) == 2u && (flags & 8u) == 0u &&
        load8(env + 70u) != 1u) {
        priority_index = 4u;
    }

    uint32_t next = load32(env + 72u);
    next += load32(env + 100u);
    store32(env + 72u, next & 0x0fffffffu);

    uint16_t counter = load16(env + 126u);
    store16(env + 126u, (uint16_t)(counter + 1u));

    uintptr_t priority_entry = (uintptr_t)rwip_priority + 2u * priority_index;
    uint8_t priority;
    if (raise_priority != 0) {
        priority = load8(env + 22u);
        priority = (uint8_t)(priority + load8(priority_entry + 1u));
    } else {
        priority = load8(priority_entry);
    }
    store8(env + 22u, priority);

    return ((uint32_t (*)(uint32_t, uint32_t, uint32_t))
            r_ip_funcs_p[936 / 4])(link_id, time, (flags >> 8) & 1u);
}
