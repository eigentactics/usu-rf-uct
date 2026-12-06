/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_rf_coex_cfg_p;
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint32_t (*module_slot_fn)(void *, uint32_t, uint32_t, uint32_t);

static uint16_t load_u16(const volatile uint8_t *p)
{
    return *(const volatile alias_u16 *)p;
}

static uint32_t load_u32(const volatile uint8_t *p)
{
    return *(const volatile alias_u32 *)p;
}

static const volatile uint8_t *load_coex_root(void)
{
    return *(void *volatile *)&bt_rf_coex_cfg_p;
}

static const volatile uint8_t *load_adv_config(const volatile uint8_t *root)
{
    return (const volatile uint8_t *)(uintptr_t)load_u32(root + 52);
}

uint32_t r_lld_ext_adv_dynamic_pti_get(void *env, uint32_t arg1,
                                      uint32_t arg2, uint32_t output_addr)
{
    volatile uint8_t *state = env;
    volatile uint8_t *out = (volatile uint8_t *)(uintptr_t)output_addr;
    const volatile uint8_t *cfg = load_adv_config(load_coex_root());
    uint32_t first_limit = 625u * cfg[13];
    uint32_t interval = load_u32(state + 108);
    uint32_t threshold_offset;

    if (interval <= first_limit)
        threshold_offset = 16;
    else if (interval <= 625u * cfg[14])
        threshold_offset = 18;
    else if (interval <= 625u * cfg[15])
        threshold_offset = 20;
    else
        threshold_offset = 22;

    int32_t threshold = 2 * (int32_t)load_u16(cfg + threshold_offset);
    module_slot_fn get_time = (module_slot_fn)r_modules_funcs_p[177];
    uint32_t now = get_time(env, arg1, 625u, interval);

    uint32_t elapsed = (now - load_u32(state + 152)) & UINT32_C(0x0fffffff);
    int32_t delta = (int32_t)elapsed;
    if (elapsed > UINT32_C(0x08000000))
        delta -= INT32_C(0x10000000);

    uint8_t last;
    if (delta < threshold || (state[149] != 0 && arg1 == 0 && arg2 == 0)) {
        cfg = load_adv_config(load_coex_root());
        arg2 = 0;
        last = cfg[2];
    } else {
        const volatile uint8_t *root = load_coex_root();
        *(volatile alias_u32 *)(state + 152) = now;
        cfg = load_adv_config(root);

        out[3] = cfg[3];
        out[4] = cfg[4];
        out[7] = cfg[7];
        out[8] = cfg[8];
        out[11] = cfg[11];
        out[12] = cfg[12];
        out[9] = cfg[9];
        out[10] = cfg[10];
        out[5] = cfg[5];
        out[6] = cfg[6];
        out[0] = cfg[0];
        last = cfg[1];
    }

    out[1] = last;
    state[150] = (uint8_t)arg2;
    return now;
}
