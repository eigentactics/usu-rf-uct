/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t nvs_op2str(uint32_t op)
{
    static const char *const names[] = {
        "write layer",
        "read layer",
        "write assoc",
        "read assoc",
        "write max layer",
        "read max layer",
        "destroy"
    };

    return (uint32_t)(uintptr_t)(op < sizeof names / sizeof names[0]
                                ? names[op] : "unknown");
}
