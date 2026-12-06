/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t mesh_rt_change_timeout_process(void);

uint32_t mesh_timer_rt_change(void)
{
    return mesh_rt_change_timeout_process();
}
