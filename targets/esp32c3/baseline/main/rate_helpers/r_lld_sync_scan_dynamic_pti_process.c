/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_rf_coex_cfg_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*module_check_fn)(void *, uint32_t);
typedef uint64_t (*module_clock_fn)(void);
typedef uint32_t (*platform_assert_fn)(uint32_t, const char *, uint32_t);

static const volatile uint8_t *pti_config(const volatile uint8_t *base)
{
    return *(const volatile uint8_t *const volatile *)(base + 64);
}

static uint32_t pti_assert(uint32_t line)
{
    return ((platform_assert_fn)r_plf_funcs_p[2])(0, "lld_sync.c", line);
}

uint32_t r_lld_sync_scan_dynamic_pti_process(void *env, uint32_t event)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    volatile uint8_t *state = env;
    const volatile uint8_t *base;
    const volatile uint8_t *cfg;
    volatile uint32_t *reg;
    uint32_t result, active, index;
    uint32_t field8, field30, field0, field29;

    if (env == 0)
        return 0;

    result = ((module_check_fn)r_modules_funcs_p[106])(env, event);
    if (result == 0)
        return 0;

    if (event == 0) {
        result = (uint32_t)((module_clock_fn)r_modules_funcs_p[177])();
        if (state[101] == 0) {
            uint32_t deadline = *(volatile uint32_t *)(state + 108);
            uint32_t elapsed = (result - deadline) & clock_mask;

            if (elapsed <= UINT32_C(0x08000000) ||
                ((deadline - result) & clock_mask) == 0) {
                *(volatile uint32_t *)(state + 104) = result;
                state[101] = 1;
            }
        }
    } else if (event <= 3 && state[101] != 0) {
        uint32_t start, scale, delay, bound;

        result = (uint32_t)((module_clock_fn)r_modules_funcs_p[177])();
        base = *(void *volatile *)&bt_rf_coex_cfg_p;
        cfg = pti_config(base);
        start = *(volatile uint32_t *)(state + 104);
        scale = cfg[7];
        delay = (((result - start) & clock_mask) * scale) / 100u;

        bound = (uint32_t)*(const volatile uint16_t *)(cfg + 8) << 1;
        if (delay >= bound) {
            bound = (uint32_t)*(const volatile uint16_t *)(cfg + 10) << 1;
            if (delay <= bound)
                bound = delay;
        }

        *(volatile uint32_t *)(state + 108) = (result + bound) & clock_mask;
        state[101] = 0;
    }

    base = *(void *volatile *)&bt_rf_coex_cfg_p;
    active = state[101];
    cfg = pti_config(base);
    if (active != 0) {
        field0 = cfg[3];
        field29 = cfg[4];
        field8 = cfg[0];
        field30 = cfg[1];
    } else {
        field30 = cfg[2];
        field8 = 0;
        field0 = 0;
        field29 = 0;
    }

    index = state[85];

    if (index > 11)
        result = pti_assert(0x299b);
    field8 <<= 8;
    if ((field8 & UINT32_C(0x0000f000)) != 0)
        result = pti_assert(0x299d);

    reg = (volatile uint32_t *)(uintptr_t)
        (UINT32_C(0x6003132c) + 4u * index);
    *reg = (*reg & UINT32_C(0xfffff0ff)) | field8;

    if (index > 11)
        result = pti_assert(0x294a);
    field30 <<= 30;
    if ((field30 & UINT32_C(0x80000000)) != 0)
        result = pti_assert(0x294c);
    *reg = (*reg & UINT32_C(0xbfffffff)) | field30;

    if (index > 11)
        result = pti_assert(0x29bb);
    if ((field0 & UINT32_C(0xf0)) != 0)
        result = pti_assert(0x29bd);
    *reg = (*reg & UINT32_C(0xfffffff0)) | field0;

    if (index > 11)
        result = pti_assert(0x295a);
    field29 <<= 29;
    if ((field29 & UINT32_C(0xc0000000)) != 0)
        result = pti_assert(0x295c);
    *reg = (*reg & UINT32_C(0xdfffffff)) | field29;

    return result;
}
