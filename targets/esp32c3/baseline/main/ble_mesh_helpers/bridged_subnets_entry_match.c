/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int bridged_subnets_entry_match(const void *entry, uint32_t selector,
                                uint32_t net_idx)
{
    const unsigned char *bytes = entry;
    const uint32_t b3 = bytes[3];
    const uint32_t b2 = bytes[2];
    const uint32_t second = ((b3 << 8) | b2) >> 4;

    if (selector == 2u)
        return net_idx == second;

    const uint32_t first = ((b2 & 0x0fu) << 8) | bytes[1];

    if (selector == 3u)
        return net_idx == first || net_idx == second;

    return selector != 1u || net_idx == first;
}
