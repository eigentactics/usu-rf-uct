/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t mesh_conn_leave[712];

uint32_t esp_mesh_txupQ_pending_delete_child(uint32_t child)
{
    if (child == UINT32_MAX || (int32_t)child > 9)
        return UINT32_MAX;

    uint32_t offset = child << 6;
    memset((void *)((uintptr_t)mesh_conn_leave + offset), 0, 64);
    return 0;
}
