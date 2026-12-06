/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_ext_vote_state[28];
extern uint8_t g_is_root_fixed;
extern uint8_t g_mesh_ie[58];
extern void mesh_waive_root(uint32_t, uint32_t, uint32_t);

typedef uint32_t mesh_word_t __attribute__((__may_alias__));

uint32_t esp_mesh_revote_root(uint32_t arg0, uint32_t arg1)
{
    volatile uint8_t *state = g_mesh_ext_vote_state;

    if ((*(volatile mesh_word_t *)state & 3u) != 0u)
        return 0;

    if (g_is_root_fixed == 0u) {
        ((volatile uint8_t *)g_mesh_ie)[50] = (uint8_t)arg1;
        state[0] = (uint8_t)((state[0] & 0xf8u) | 3u);
    }

    *(volatile mesh_word_t *)(state + 20) = arg1;
    mesh_waive_root(1u, arg0, arg1);
    return 0;
}
