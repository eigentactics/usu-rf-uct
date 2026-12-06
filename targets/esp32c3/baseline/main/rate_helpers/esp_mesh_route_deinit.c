/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t is_route_inited;
extern uint8_t mesh_route_table[80];
extern uint8_t rt_change_timer[20];
extern void **g_osi_funcs_p;
extern void mesh_free(void *, const char *, int);

/* Keep the external memset call even when built with optimizations. */
extern void *route_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t route_word_t __attribute__((__may_alias__));

static inline uint32_t call_timer_op(void *entry)
{
    register uintptr_t arg_result __asm__("a0") = (uintptr_t)rt_change_timer;

    /* Capture a0 without assuming that the timer callback has a C return value. */
    __asm__ volatile(
        "jalr ra, 0(%1)"
        : "+r"(arg_result)
        : "r"(entry)
        : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory");

    return (uint32_t)arg_result;
}

static uint32_t __attribute__((__used__, __noinline__))
mesh_route_deinit_impl(uint32_t incoming_a0)
{
    static const char caller[] = "esp_mesh_route_deinit";

    if (is_route_inited == 0)
        return incoming_a0;

    for (size_t offset = 40; offset < sizeof mesh_route_table; offset += 4) {
        route_word_t *slot = (route_word_t *)(mesh_route_table + offset);
        uint32_t address = *slot;

        if (address != 0) {
            mesh_free((void *)(uintptr_t)address, caller, 79);
            *slot = 0;
        }
    }

    route_memset(mesh_route_table, 0, sizeof mesh_route_table);

    (void)call_timer_op(g_osi_funcs_p[57]);
    uint32_t result = call_timer_op(g_osi_funcs_p[58]);
    is_route_inited = 0;
    return result;
}

uint32_t __attribute__((__naked__)) esp_mesh_route_deinit(void)
{
    /* The original early return leaves the incoming a0 unchanged. */
    __asm__("tail mesh_route_deinit_impl");
}
