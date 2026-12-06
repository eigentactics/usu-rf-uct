/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t mesh_ie_monitor_timeout_process(void);

uint32_t mesh_timer_mie_monitor(void)
{
    return mesh_ie_monitor_timeout_process();
}
