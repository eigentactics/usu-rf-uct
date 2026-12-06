/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t vote_done2str(uint32_t reason)
{
    static const char *const names[] = {
        "MESH_VOTE_STOP_FROM_SCAN",
        "MESH_VOTE_STOP_FROM_MGMT",
        "MESH_VOTE_STOP_FROM_EVENT",
        "MESH_VOTE_STOP_FROM_HEALING",
        "MESH_VOTE_STOP_FROM_REQ",
        "MESH_VOTE_STOP_FROM_DISCONNECT",
        "MESH_VOTE_STOP_FROM_MAX"
    };
    uint32_t index = reason - 1u;
    const char *name = index < 7u ? names[index] : "Unknown";

    return (uint32_t)(uintptr_t)name;
}
