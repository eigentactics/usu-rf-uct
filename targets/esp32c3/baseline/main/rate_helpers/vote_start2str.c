/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t vote_start2str(uint32_t value)
{
    static const char *const reasons[] = {
        "MESH_VOTE_START_FROM_MGMT",
        "MESH_VOTE_START_FROM_EVENT",
        "MESH_VOTE_START_FROM_MAX"
    };
    uint32_t index = value - 1u;

    return (uint32_t)(uintptr_t)(index < 3u ? reasons[index] : "Unknown");
}
