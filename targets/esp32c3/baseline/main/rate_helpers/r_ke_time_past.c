/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

uint32_t r_ke_time_past(uint32_t time)
{
    void **funcs = r_modules_funcs_p;
    uint32_t (*time_cmp)(uint32_t, uint32_t) =
        (uint32_t (*)(uint32_t, uint32_t))funcs[168 / 4];
    uint32_t (*get_time)(void) =
        (uint32_t (*)(void))funcs[164 / 4];

    uint32_t now = get_time();
    return time_cmp(now, time);
}
