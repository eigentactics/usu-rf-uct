/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t g_mesh_max_layer;
extern void ieee80211_vnd_mesh_roots_set(uint32_t, void *, uint32_t);

uint32_t _mesh_remove_gone(uint32_t type, void *buffer, uint32_t count)
{
    if (buffer == 0 || type != 6u || count == 0u)
        return 0;

    uint16_t layer = (uint16_t)(g_mesh_max_layer - 1u);
    unsigned char *bytes = buffer;

    bytes[0] = (unsigned char)layer;
    bytes[1] = (unsigned char)(layer >> 8);

    ieee80211_vnd_mesh_roots_set(count == 1u ? 0u : 2u, buffer, 1u);
    return 0;
}
