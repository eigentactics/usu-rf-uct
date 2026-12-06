/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t roots_type2str(uint32_t type)
{
    static const char *const names[] = {
        "announce", "yield", "fixed", "gone", "stop", "unknown", "scan"
    };

    return (uint32_t)(uintptr_t)(type <= 6u ? names[type] : names[5]);
}
