/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_standalone_sta;
extern uint8_t g_mesh_ie[58];
extern uint8_t root_connect_timer[20];
extern uint32_t s_root_connect_timer_armed;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_sta_connect(const char *, int);

typedef void (*timer_disarm_fn)(void *);
typedef uint32_t (*timer_arm_fn)(void *, uint32_t, uint32_t);

static uint32_t mesh_root_connect_timeout_active(void)
    __asm__("mesh_root_connect_timeout_active")
    __attribute__((used, noinline));

static uint32_t mesh_root_connect_timeout_active(void)
{
    static const char caller[] = "mesh_root_connect_timeout_process";

    ((timer_disarm_fn)g_osi_funcs_p[57])(root_connect_timer);

    uint32_t armed = s_root_connect_timer_armed + UINT32_C(1);
    s_root_connect_timer_armed = armed;

    uint8_t limit = g_mesh_ie[16];
    uint8_t current = g_mesh_ie[17];

    /* The original compares the counter as a signed RV32 value. */
    if (current != limit &&
        ((armed & UINT32_C(0x80000000)) != 0 || armed < limit)) {
        return ((timer_arm_fn)g_osi_funcs_p[56])(root_connect_timer, 1000, 0);
    }

    return esp_mesh_sta_connect(caller, 1817);
}

__attribute__((naked))
uint32_t mesh_root_connect_timeout_process(void)
{
    /* The standalone path returns without changing the incoming a0. */
    __asm__(
        "lui t0, %hi(g_is_standalone_sta)\n\t"
        "lbu t0, %lo(g_is_standalone_sta)(t0)\n\t"
        "bnez t0, 1f\n\t"
        "tail mesh_root_connect_timeout_active\n"
        "1:\n\t"
        "ret\n\t"
    );
}
