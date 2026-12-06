/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t mesh_is_better_parent(uint32_t a, uint32_t b,
                               uint32_t c, uint32_t d)
{
    if (a < c)
        return 1;
    if (a != c || b >= d)
        return 0;

    return d - b - UINT32_C(2) < UINT32_C(0x7ffffffe);
}
