/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t sch_alarm_env[];

uint32_t r_sch_alarm_init(uint32_t arg)
{
    uint32_t adjusted = (uint8_t)(arg - 1u);

    if (adjusted > 1u)
        return adjusted;

    typedef uint32_t (*alarm_init_fn)(uint8_t *);
    return ((alarm_init_fn)r_modules_funcs_p[11])(sch_alarm_env);
}
