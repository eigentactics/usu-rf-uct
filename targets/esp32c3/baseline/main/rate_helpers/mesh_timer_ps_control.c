/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t mesh_ps_control_timeout_process(void);

uint32_t mesh_timer_ps_control(void)
{
    return mesh_ps_control_timeout_process();
}
