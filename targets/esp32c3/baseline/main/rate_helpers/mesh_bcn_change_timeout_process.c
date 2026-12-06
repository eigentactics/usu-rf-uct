/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_standalone_sta;
extern void **g_osi_funcs_p;
extern uint8_t bcn_change_timer[20];
extern uint32_t s_mesh_beacon_interval;
extern uint32_t esp_mesh_set_beacon_interval(uint32_t interval);

uint32_t mesh_bcn_change_timeout_process(void)
{
    /* The standalone path returns without modifying the incoming a0. */
    register uint32_t incoming_a0 __asm__("a0");
    __asm__ volatile ("" : "=r"(incoming_a0) : : "memory");

    if (g_is_standalone_sta != 0)
        return incoming_a0;

    typedef void (*timer_disarm_fn)(void *);
    timer_disarm_fn disarm =
        (timer_disarm_fn)g_osi_funcs_p[228 / sizeof(void *)];

    disarm(bcn_change_timer);
    return esp_mesh_set_beacon_interval(s_mesh_beacon_interval);
}
