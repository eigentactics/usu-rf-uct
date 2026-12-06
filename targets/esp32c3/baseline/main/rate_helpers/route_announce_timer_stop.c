/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern uint8_t route_announce_timer[20];

uint32_t route_announce_timer_stop(void)
{
    typedef uint32_t (*timer_stop_fn)(void *);
    timer_stop_fn stop = (timer_stop_fn)g_osi_funcs_p[228 / 4];
    return stop(route_announce_timer);
}
