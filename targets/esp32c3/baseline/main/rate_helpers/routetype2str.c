/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t routetype2str(uint32_t type)
{
    static const char *const names[] = {
        "MESH_ROUTE_TABLE_NEW",
        "MESH_ROUTE_TABLE_FREE",
        "MESH_ROUTE_TABLE_UPDTAE"
    };

    return (uint32_t)(uintptr_t)(type <= 2u ? names[type] : "Unknown");
}
