/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_timer_func;
extern void **g_osi_funcs_p;

extern uint8_t route_announce_timer[20];
extern uint8_t mie_monitor_timer[20];
extern uint8_t bcn_change_timer[20];
extern uint8_t root_connect_timer[20];
extern uint8_t candidate_monitor_timer[20];
extern uint8_t ps_control_timer[20];

typedef void (*timer_disarm_fn)(void *);
typedef uint32_t (*timer_done_fn)(void *);

static uint32_t delete_timer(void *timer)
{
    /* Reload the table after disarming, as the callback may change it. */
    ((timer_disarm_fn)g_osi_funcs_p[228 / 4])(timer);
    return ((timer_done_fn)g_osi_funcs_p[232 / 4])(timer);
}

uint32_t mesh_nwk_delete_timers(void)
{
    mesh_timer_func = (void *)0;

    (void)delete_timer(route_announce_timer);
    (void)delete_timer(mie_monitor_timer);
    (void)delete_timer(bcn_change_timer);
    (void)delete_timer(root_connect_timer);
    (void)delete_timer(candidate_monitor_timer);
    return delete_timer(ps_control_timer);
}
