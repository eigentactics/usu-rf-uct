/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint8_t s_mesh_roots_ie_life[32];
extern void **g_osi_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) mesh_word_t;
typedef uint64_t (*mesh_time_fn_t)(void);

static uint32_t reset_window_impl(uint32_t index, uint32_t incoming_a1)
    __asm__("mesh_reset_window_open_time_impl")
    __attribute__((__used__, __noinline__));

static uint32_t reset_window_impl(uint32_t index, uint32_t incoming_a1)
{
    const volatile uint8_t *roots = wifi_vnd_ext_mesh_roots;
    const volatile uint8_t *entry = roots + (index << 3);

    if ((*(const volatile mesh_word_t *)entry & 1u) == 0)
        return UINT32_MAX;
    if (entry[1] > 4u)
        return UINT32_MAX;

    volatile uint8_t *life =
        s_mesh_roots_ie_life + ((uint32_t)(uint8_t)(index - 2u) << 4);
    volatile mesh_word_t *stamp = (volatile mesh_word_t *)(life + 8);
    uint32_t lo = stamp[0];
    uint32_t hi = stamp[1];

    if ((lo | hi) != 0 && incoming_a1 == 0 && (roots[0] & 1u) == 0)
        return 0;

    mesh_time_fn_t get_time = (mesh_time_fn_t)g_osi_funcs_p[264u / 4u];
    uint64_t now = get_time();
    stamp[0] = (uint32_t)now;
    stamp[1] = (uint32_t)(now >> 32);
    life[0] = 0;
    return 0;
}

/* The original entry reads a1 despite its one-argument prototype. */
__attribute__((__naked__))
uint32_t _mesh_reset_window_open_time(uint32_t index __attribute__((__unused__)))
{
    __asm__("tail mesh_reset_window_open_time_impl");
}
