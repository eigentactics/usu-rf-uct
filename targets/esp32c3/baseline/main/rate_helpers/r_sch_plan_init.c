/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_time_msb[];
extern uint8_t sch_plan_env[];
extern void **r_modules_funcs_p;

uint32_t r_sch_plan_init(uint32_t arg)
{
    uint32_t mode = (uint8_t)(arg - UINT32_C(1));

    if (mode > 1)
        return mode;

    g_time_msb[0] = 0;

    typedef uint32_t (*init_fn)(uint8_t *);
    return ((init_fn)r_modules_funcs_p[11])(sch_plan_env);
}
