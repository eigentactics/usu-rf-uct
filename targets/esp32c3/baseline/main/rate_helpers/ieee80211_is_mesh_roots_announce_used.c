/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];

uint32_t ieee80211_is_mesh_roots_announce_used(void)
{
    return (uint32_t)wifi_vnd_ext_mesh_roots[0] & UINT32_C(1);
}
