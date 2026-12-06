/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t mesh_ie_type2str(uint32_t type)
{
    static const char *const names[] = {
        "idle", "root", "node", "leaf", "sta"
    };

    const char *name = type < sizeof(names) / sizeof(names[0])
                       ? names[type]
                       : "unknown";
    return (uint32_t)(uintptr_t)name;
}
