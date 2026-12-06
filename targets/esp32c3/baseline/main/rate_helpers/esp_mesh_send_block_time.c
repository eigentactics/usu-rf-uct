/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_packet_lifetime;

uint32_t esp_mesh_send_block_time(uint32_t time)
{
    g_mesh_packet_lifetime = time;
    return 0;
}
