/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;

typedef void (*osi_hook_t)(void);

typedef struct {
    uint32_t low_word;
    uint32_t high_word;
} clock_result_t;

typedef clock_result_t (*clock_hook_t)(void);

uint32_t r_ke_time(void)
{
    ((osi_hook_t)r_osi_funcs_p[5])();

    clock_result_t clock = ((clock_hook_t)r_modules_funcs_p[177])();
    uint32_t time = (uint32_t)(clock.low_word << 4) >> 9;

    ((osi_hook_t)r_osi_funcs_p[6])();
    return time;
}
