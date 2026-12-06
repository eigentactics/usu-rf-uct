/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_standalone_sta;
extern uint32_t s_mesh_beacon_interval;
extern uint8_t bcn_change_timer[20];
extern void **g_osi_funcs_p;

uint32_t mesh_bcn_change_timer_start(uint32_t interval)
{
    if (g_is_standalone_sta != 0)
        return interval;

    s_mesh_beacon_interval = interval;

    typedef uint32_t (*timer_arm_fn)(void *, uint32_t, uint32_t);
    timer_arm_fn timer_arm = (timer_arm_fn)g_osi_funcs_p[56];
    return timer_arm(bcn_change_timer, 10000u, 0u);
}
