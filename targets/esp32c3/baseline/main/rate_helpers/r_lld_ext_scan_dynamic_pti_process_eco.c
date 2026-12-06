/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void **r_modules_funcs_p;
extern uint32_t r_lld_ext_scan_dynamic_pti_process(uint32_t, uint32_t);

typedef uint32_t scan_env_word_t __attribute__((__may_alias__));
typedef uint32_t (*scan_pti_callback_t)(uint32_t, uint32_t);

uint32_t r_lld_ext_scan_dynamic_pti_process_eco(uint32_t scan, uint32_t arg)
{
    if (scan == 0 || *(const scan_env_word_t *)lld_scan_env == 0)
        return scan;

    scan_pti_callback_t callback = (scan_pti_callback_t)r_modules_funcs_p[100];
    uint32_t result = callback(scan, arg);

    if (result == 0)
        return result;

    const uint8_t *state = (const uint8_t *)(uintptr_t)scan;
    if (state[57] == 1 && state[61] == 2 && arg - UINT32_C(2) <= UINT32_C(1))
        return result;

    return r_lld_ext_scan_dynamic_pti_process(scan, arg);
}
