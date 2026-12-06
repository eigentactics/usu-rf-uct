/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];

uint32_t _mesh_roots_num_reach_max(uint32_t index)
{
    uint32_t offset = index << 3;
    return wifi_vnd_ext_mesh_roots[offset + 1u] >= 5u;
}
