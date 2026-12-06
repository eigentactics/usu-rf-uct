/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t opt_type2str(uint32_t type)
{
    static const char *const names[] = {
        "root switch",
        "root waive",
        "add announce",
        "remove announce",
        "routing table",
        "chain ttl",
        "group",
        "DS address",
        "rate",
        "max"
    };
    static const char unknown[] = "unknown";
    uint32_t index = type - UINT32_C(1);
    const char *name = index < UINT32_C(10) ? names[index] : unknown;

    return (uint32_t)(uintptr_t)name;
}
