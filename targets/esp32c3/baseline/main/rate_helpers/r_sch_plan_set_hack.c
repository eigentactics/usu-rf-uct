/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t sch_plan_env[];

uint32_t r_sch_plan_set_hack(uint32_t arg)
{
    typedef uint32_t (*plan_set_fn)(uint8_t *, uint32_t);
    plan_set_fn plan_set = (plan_set_fn)r_modules_funcs_p[17];
    return plan_set(sch_plan_env, arg);
}
