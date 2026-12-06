/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

uint32_t r_rwip_wlcoex_set(uint32_t enable)
{
    typedef uint32_t (*coex_callback_t)(uint32_t);

    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x60031150u;
    uint32_t value = *control;

    if (enable == 0u) {
        *control = value & ~2u;
        value = *control;
        *control = value & ~1u;
        return 0u;
    }

    *control = value | 2u;
    value = *control;
    *control = value | 1u;

    value = ((coex_callback_t)r_modules_funcs_p[103])(0u);
    *(volatile uint32_t *)(uintptr_t)0x6003115cu = value;

    value = ((coex_callback_t)r_modules_funcs_p[103])(1u);
    *(volatile uint32_t *)(uintptr_t)0x60031160u = value;
    return value;
}
