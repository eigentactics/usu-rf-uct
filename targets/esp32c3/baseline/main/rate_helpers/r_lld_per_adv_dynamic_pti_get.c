/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_rf_coex_cfg_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint64_t (*module_time_fn)(void *, uint32_t);
typedef uint32_t (*ip_check_fn)(uint32_t);

static const volatile uint8_t *pti_config(void)
{
    const uint8_t *base = (const uint8_t *)bt_rf_coex_cfg_p;
    uint32_t address = *(const volatile alias_u32 *)(base + 56);
    return (const volatile uint8_t *)(uintptr_t)address;
}

uint32_t r_lld_per_adv_dynamic_pti_get(void *env, uint32_t output_address)
{
    uint8_t *state = (uint8_t *)env;
    volatile uint8_t *output = (volatile uint8_t *)(uintptr_t)output_address;
    const volatile uint8_t *cfg = pti_config();

    uint32_t threshold = (uint32_t)cfg[9] * 625u;
    uint32_t interval = *(const volatile alias_u32 *)(state + 68);
    unsigned delay_offset;

    if (interval <= threshold)
        delay_offset = 12;
    else if (interval <= (uint32_t)cfg[10] * 625u)
        delay_offset = 14;
    else if (interval <= (uint32_t)cfg[11] * 625u)
        delay_offset = 16;
    else
        delay_offset = 18;

    int32_t delay = (int32_t)*(const volatile alias_u16 *)(cfg + delay_offset) * 2;
    module_time_fn read_time = (module_time_fn)r_modules_funcs_p[708 / 4];
    uint32_t now = (uint32_t)read_time(env, output_address);

    ip_check_fn check = (ip_check_fn)r_ip_funcs_p[400 / 4];
    uint32_t result = check(((const volatile uint8_t *)state)[82]);

    if (result == 0) {
        uint32_t last = *(const volatile alias_u32 *)(state + 92);
        uint32_t wrapped = (now - last) & UINT32_C(0x0fffffff);
        int32_t elapsed = (int32_t)wrapped;

        if (wrapped > UINT32_C(0x08000000))
            elapsed -= INT32_C(0x10000000);

        if (elapsed < delay) {
            cfg = pti_config();
            output[1] = cfg[2];
            return result;
        }
    }

    const uint8_t *base = (const uint8_t *)bt_rf_coex_cfg_p;
    *(volatile alias_u32 *)(state + 92) = now;
    cfg = (const volatile uint8_t *)(uintptr_t)
        *(const volatile alias_u32 *)(base + 56);

    for (unsigned i = 3; i <= 8; ++i)
        output[i] = cfg[i];
    output[0] = cfg[0];
    output[1] = cfg[1];

    return result;
}
