/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t esp_mesh_get_sub_capacity(uint32_t first, uint32_t second,
                                   uint32_t factor)
{
    if (first == 0 || factor == 0 || first == second)
        return 0;

    uint32_t limit = first < 6u ? first : 6u;
    uint32_t count = (limit - second - 1u) & 0xffffu;

    /* The assembly interprets the low 16 bits as a signed count. */
    if (count == 0 || count >= 0x8000u)
        return factor;

    uint32_t sum = 0;
    uint32_t power = 1;

    do {
        power *= factor;
        sum += power;
    } while (--count != 0);

    return sum > 1000u ? 1000u : sum;
}
