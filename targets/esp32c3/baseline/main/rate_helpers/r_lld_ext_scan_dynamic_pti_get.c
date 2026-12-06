/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void *bt_rf_coex_cfg_p;
extern void **r_modules_funcs_p;

typedef uint32_t scan_word_t __attribute__((__may_alias__));
typedef uint16_t scan_half_t __attribute__((__may_alias__));

/* On RV32, the low word of the callback result is returned in a0. */
typedef uint64_t (*scan_clock_fn_t)(uint32_t, uint32_t, uint32_t);

static uint32_t scan_load_word(const volatile void *p)
{
    return *(const volatile scan_word_t *)p;
}

static uint16_t scan_load_half(const volatile void *p)
{
    return *(const volatile scan_half_t *)p;
}

static void scan_store_word(volatile void *p, uint32_t value)
{
    *(volatile scan_word_t *)p = value;
}

static volatile uint8_t *scan_get_env(void)
{
    return (volatile uint8_t *)(uintptr_t)scan_load_word(lld_scan_env);
}

uint32_t r_lld_ext_scan_dynamic_pti_get(uint32_t arg0, uint32_t mode,
                                      uint32_t output_addr)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    const uint32_t half_cycle = UINT32_C(0x08000000);
    volatile uint8_t *out = (volatile uint8_t *)(uintptr_t)output_addr;
    uint32_t result = arg0;

    if (mode == 0) {
        scan_clock_fn_t clock = (scan_clock_fn_t)r_modules_funcs_p[177];
        uint32_t now = (uint32_t)clock(arg0, 0, output_addr);
        volatile uint8_t *env = scan_get_env();

        result = now;
        if (env[23] == 0) {
            uint32_t deadline = scan_load_word(env + 28);

            result = half_cycle;
            if (((now - deadline) & clock_mask) <= half_cycle ||
                ((deadline - now) & clock_mask) == 0) {
                scan_store_word(env + 24, now);
                env[23] = 1;
            }
        }
    } else if (mode <= 3 && scan_get_env()[23] != 0) {
        scan_clock_fn_t clock = (scan_clock_fn_t)r_modules_funcs_p[177];
        uint32_t now = (uint32_t)clock(arg0, mode - 1, output_addr);
        const volatile uint8_t *cfg = bt_rf_coex_cfg_p;
        volatile uint8_t *env = scan_get_env();
        const volatile uint8_t *table;
        uint32_t start;
        uint32_t scale;
        uint32_t delay;
        uint32_t limit;

        result = scan_load_word(cfg + 60);
        table = (const volatile uint8_t *)(uintptr_t)result;
        start = scan_load_word(env + 24);
        scale = table[7];
        delay = (((now - start) & clock_mask) * scale) / 100u;

        limit = 2u * scan_load_half(table + 8);
        if (delay < limit) {
            delay = limit;
        } else {
            limit = 2u * scan_load_half(table + 10);
            if (delay > limit)
                delay = limit;
        }

        scan_store_word(env + 28, (now + delay) & clock_mask);
        env[23] = 0;
    }

    {
        volatile uint8_t *env = scan_get_env();
        const volatile uint8_t *cfg = bt_rf_coex_cfg_p;
        uint8_t active = env[23];
        const volatile uint8_t *table =
            (const volatile uint8_t *)(uintptr_t)scan_load_word(cfg + 60);

        if (active != 0) {
            out[3] = table[3];
            out[4] = table[4];
            out[5] = table[5];
            out[6] = table[6];
            out[0] = table[0];
            out[1] = table[1];
        } else {
            out[1] = table[2];
        }
    }

    return result;
}
