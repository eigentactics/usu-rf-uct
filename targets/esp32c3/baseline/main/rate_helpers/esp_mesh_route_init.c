/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t is_route_inited;
extern uint8_t mesh_route_table[80];
extern uint8_t rt_change_timer[20];
extern void **g_osi_funcs_p;
extern void mesh_rt_change_timeout(void *);

typedef uint32_t timer_word_t __attribute__((__may_alias__));
typedef void (*timer_callback_t)(void *);
typedef void (*timer_setfn_t)(void *, timer_callback_t, void *);

uint32_t esp_mesh_route_init(void)
{
    if (is_route_inited != 0)
        return 0;

    /* Keep the external memset call rather than inlining the clear. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    clear(mesh_route_table, 0, sizeof mesh_route_table);

    for (size_t offset = 0; offset < sizeof rt_change_timer;
         offset += sizeof(timer_word_t)) {
        *(volatile timer_word_t *)(rt_change_timer + offset) = 0;
    }

    /* The OSI timer registration entry is at byte offset 236 on RV32. */
    timer_setfn_t setfn = (timer_setfn_t)g_osi_funcs_p[236 / 4];
    setfn(rt_change_timer, mesh_rt_change_timeout, NULL);

    is_route_inited = 1;
    return 0;
}
