/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern uint8_t rt_change_timer[20];
extern uint32_t g_mesh_is_root;
extern uint8_t g_mesh_ie[58];
extern uint32_t g_mesh_init_ps_type;
extern int32_t esp_mesh_set_beacon_interval(int interval_ms);

uint32_t mesh_rt_change_timeout_process(void)
{
    typedef uint32_t (*timer_disarm_fn)(void *);
    timer_disarm_fn disarm = (timer_disarm_fn)g_osi_funcs_p[57];
    uint32_t result = disarm(rt_change_timer);

    if (*(const unsigned char *)&g_mesh_is_root != 0 && g_mesh_ie[17] != 0)
        return (uint32_t)esp_mesh_set_beacon_interval(
            g_mesh_init_ps_type != 0 ? 300 : 1000);

    return result;
}
