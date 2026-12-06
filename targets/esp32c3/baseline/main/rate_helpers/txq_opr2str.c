/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t txq_opr2str(uint32_t operation)
{
    static const char *const names[] = {
        "up decrease",
        "up increase",
        "down decrease",
        "down increase"
    };

    return (uint32_t)(uintptr_t)(operation < 4u ? names[operation] : "unknown");
}
