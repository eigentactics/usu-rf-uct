/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t optype2str(uint32_t type)
{
    const char *name;

    switch (type) {
    case 3:
        name = "MESH_OPT_ANNOUNCE_ADD";
        break;
    case 4:
        name = "MESH_OPT_ANNOUNCE_RMV";
        break;
    case 7:
        name = "MESH_OPT_SEND_GROUP";
        break;
    default:
        name = "Unknown";
        break;
    }

    return (uint32_t)(uintptr_t)name;
}
