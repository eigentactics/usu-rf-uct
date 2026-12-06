/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_ann_interval[8];

typedef uint32_t mesh_interval_word __attribute__((__may_alias__));

uint32_t esp_mesh_set_announce_interval(uint32_t first, uint32_t second)
{
    if (first < 500u || first > INT32_MAX ||
        second < 3000u || second > INT32_MAX) {
        return 0x4008u;
    }

    *(mesh_interval_word *)(void *)&g_mesh_ann_interval[0] = first;
    *(mesh_interval_word *)(void *)&g_mesh_ann_interval[4] = second;
    return 0u;
}
