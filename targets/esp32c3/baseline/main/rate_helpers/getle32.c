/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t getle32(uint32_t addr)
{
    const volatile unsigned char *p =
        (const volatile unsigned char *)(uintptr_t)addr;

    uint32_t b1 = p[1];
    uint32_t b0 = p[0];
    uint32_t b2 = p[2];
    uint32_t b3 = p[3];

    return b0 | (b1 << 8) | (b2 << 16) | (b3 << 24);
}
