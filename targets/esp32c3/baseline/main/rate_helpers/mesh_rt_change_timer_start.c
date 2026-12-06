/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rt_change_timer[20];
extern void **g_osi_funcs_p;

uint32_t mesh_rt_change_timer_start(void)
{
    typedef uint32_t (*timer_arm_fn)(void *, uint32_t, uint32_t);
    timer_arm_fn arm = (timer_arm_fn)g_osi_funcs_p[56];
    return arm(rt_change_timer, 100000u, 0u);
}
