/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

uint32_t r_rwip_half_slot_2_lpcycles(uint32_t half_slots)
{
    if (half_slots > UINT32_C(0x3ffffe)) {
        typedef void (*assert_callback_t)(const char *, const char *, int);
        ((assert_callback_t)r_plf_funcs_p[2])(0, "rwip_driver.c", 590);
    }

    typedef uint32_t (*convert_callback_t)(uint32_t);
    return ((convert_callback_t)r_modules_funcs_p[169])(
        half_slots * UINT32_C(625));
}
