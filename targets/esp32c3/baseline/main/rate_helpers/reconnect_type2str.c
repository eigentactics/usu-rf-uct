/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t reconnect_type2str(uint32_t type)
{
    static const char *const names[] = {
        "reconnect",
        "stop reconnect",
        "adaptive"
    };

    return (uint32_t)(uintptr_t)(type < 3u ? names[type] : "unknown");
}
