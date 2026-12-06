/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t g_mesh_topology;
extern uint32_t g_mesh_init_ps_type;

extern uint32_t ieee80211_add_ie_esp_mesh_head(uint32_t, uint32_t,
                                               uint32_t, uint32_t,
                                               uint32_t);

uint32_t ieee80211_init_mesh_assoc_ie(uint32_t dst, uint32_t src,
                                      uint32_t arg)
{
    if (dst == 0 || src == 0)
        return dst;

    memcpy((void *)(uintptr_t)dst, (const void *)(uintptr_t)src, 58);

    uint32_t topology = g_mesh_topology;
    uint32_t ps_type = g_mesh_init_ps_type;

    return ieee80211_add_ie_esp_mesh_head(dst, topology ? 13u : 1u,
                                          ps_type ? 2u : 1u, 69u, arg)
           + 64u;
}
