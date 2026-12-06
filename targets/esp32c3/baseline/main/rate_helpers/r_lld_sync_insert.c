/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_sync_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

/* The offset-50 load is relative to the symbol itself, not its contents. */
extern uint8_t sync_cfg_bytes[] __asm__("sdk_cfg_priv_opts");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*sync_check_fn)(void *);
typedef uint32_t (*sync_reset_fn)(uint32_t);
typedef uint32_t (*exchange_base_fn)(uint32_t);
typedef void (*sync_assert_fn)(uint32_t, const char *, uint32_t);

static inline uint8_t load8(uintptr_t addr)
{
    return *(volatile const uint8_t *)addr;
}

static inline uint16_t load16(uintptr_t addr)
{
    return *(volatile const alias_u16 *)addr;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(volatile const alias_u32 *)addr;
}

static inline void store8(uintptr_t addr, uint8_t value)
{
    *(volatile uint8_t *)addr = value;
}

static inline void store16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static inline uint32_t exchange_base(void)
{
    return ((exchange_base_fn)r_plf_funcs_p[188u / 4u])(1024u);
}

static inline void sync_assert(uint32_t line)
{
    ((sync_assert_fn)r_plf_funcs_p[8u / 4u])(0u, "lld_sync.c", line);
}

uint32_t r_lld_sync_insert(uint32_t index, void *early_flag,
                          uint32_t window, uint32_t mode,
                          uint32_t inserted_flag)
{
    uintptr_t env = load32((uintptr_t)lld_sync_env + index * 4u);
    uint32_t result =
        ((sync_check_fn)r_ip_funcs_p[1712u / 4u])((void *)env);

    if (result != 0u) {
        store8((uintptr_t)early_flag, 1u);
        if (load8(env + 99u) == 1u) {
            result = ((sync_reset_fn)r_ip_funcs_p[376u / 4u])(index);
            store8(env + 99u, 0u);
        }
        return result;
    }

    uint32_t mode_hi = mode << 4;
    uint32_t mode_lo = mode << 2;
    if ((mode_hi & ~UINT32_C(0x30)) != 0u)
        sync_assert(398u);
    if ((mode_lo & ~UINT32_C(0x0c)) != 0u)
        sync_assert(399u);

    uint32_t offset = index * 90u;
    uint32_t base = exchange_base();
    store16(base + offset + 4u, (uint16_t)(0x1000u | mode_hi | mode_lo));

    if (load8(env + 99u) == 1u) {
        uint32_t channel = load8(env + 48u);
        if ((channel & ~UINT32_C(0x3f)) != 0u)
            sync_assert(917u);
        base = exchange_base();
        store16(base + offset + 22u, (uint16_t)(0x4000u | channel));

        uint16_t duration = (uint16_t)(1650u - load16(env + 82u));
        if ((duration & 0xf800u) != 0u)
            sync_assert(1728u);
        base = exchange_base();
        uint16_t old = load16(base + offset + 40u);
        base = exchange_base();
        store16(base + offset + 40u, (uint16_t)((old & 0xf800u) | duration));

        uint32_t channel_bits = (uint32_t)load8(env + 48u) << 10;
        if ((channel_bits & 0x30000u) != 0u)
            sync_assert(1589u);
        base = exchange_base();
        old = load16(base + offset + 38u);
        base = exchange_base();
        store16(base + offset + 38u,
                (uint16_t)((old & 0x03ffu) | channel_bits));
    } else {
        if (load8(env + 97u) != 0u) {
            uint16_t instant = load16(env + 80u);
            uint16_t event = load16(env + 74u);
            if ((uint16_t)(event - instant) <= 0x7ffeu) {
                uint32_t hi = load8(env + 93u);
                uint32_t lo = load8(env + 92u);
                base = exchange_base();
                store16(base + offset + 34u, (uint16_t)((hi << 8) | lo));

                hi = load8(env + 95u);
                lo = load8(env + 94u);
                base = exchange_base();
                store16(base + offset + 36u, (uint16_t)((hi << 8) | lo));

                uint32_t low_bits = load8(env + 96u) & 0x1fu;
                base = exchange_base();
                uint16_t old = load16(base + offset + 38u);
                base = exchange_base();
                store16(base + offset + 38u,
                        (uint16_t)((old & 0xffe0u) | low_bits));
                store8(env + 97u, 0u);
            }
        }

        base = exchange_base();
        store16(base + offset + 22u, 0xc000u);
        base = exchange_base();
        store16(base + offset + 40u, 0x3e72u);
        base = exchange_base();
        store16(base + offset + 70u, 0u);
    }

    uint32_t ticks = load32(env + 16u);
    uint32_t adjustment = load16((uintptr_t)sync_cfg_bytes + 50u);
    uint32_t slots = ((ticks >> 1) - adjustment + 624u) / 625u;
    base = exchange_base();
    store16(base + offset + 32u, (uint16_t)slots);

    uint16_t window_field;
    if (window < 0x4000u) {
        window_field = (uint16_t)((window + 37u) >> 1);
    } else {
        uint32_t units = (window + 624u) / 625u;
        if ((units & 0x8000u) != 0u)
            sync_assert(1195u);
        window_field = (uint16_t)(units | 0x8000u);
    }
    base = exchange_base();
    store16(base + offset + 26u, window_field);

    uint16_t event = load16(env + 74u);
    result = exchange_base();
    store16(result + offset + 80u, event);
    store8(env + 91u, 0u);
    store8((uintptr_t)inserted_flag, 1u);
    return result;
}
