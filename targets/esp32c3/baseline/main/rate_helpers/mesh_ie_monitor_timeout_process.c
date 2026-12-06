/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern uint8_t mie_monitor_timer[20];

/* Model the RV32 ABI: the tail call forwards a0 unchanged. */
extern uint32_t esp_mesh_ie_monitor(uint32_t);

uint32_t mesh_ie_monitor_timeout_process(void)
{
    typedef uint32_t (*timer_op_t)(void *);
    timer_op_t timer_op = (timer_op_t)g_osi_funcs_p[57];
    uint32_t a0 = timer_op(mie_monitor_timer);
    return esp_mesh_ie_monitor(a0);
}
