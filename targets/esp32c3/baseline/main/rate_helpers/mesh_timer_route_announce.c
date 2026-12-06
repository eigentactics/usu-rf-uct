/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t route_announce_timeout_process(void);

uint32_t mesh_timer_route_announce(void)
{
    return route_announce_timeout_process();
}
