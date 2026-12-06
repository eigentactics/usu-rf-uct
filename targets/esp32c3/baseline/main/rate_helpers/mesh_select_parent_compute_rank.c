/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uint32_t rank_load_le16(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

uint32_t mesh_select_parent_compute_rank(void *parent, void *minimum,
                                         void *unused2, void *unused3)
{
    (void)unused2;
    (void)unused3;

    if (parent == 0)
        return UINT32_C(0xffff8001);

    const unsigned char *p = parent;
    uint32_t ie_addr = rank_load_le16(p + 92)
                     | (rank_load_le16(p + 94) << 16);
    if (ie_addr == 0)
        return UINT32_C(0xffff8001);

    const unsigned char *ie = (const unsigned char *)(uintptr_t)ie_addr;
    uint32_t load = rank_load_le16(ie + 20);
    uint32_t minimum_bits = (uint32_t)(uintptr_t)minimum;
    if (minimum_bits <= INT32_MAX && minimum_bits > load)
        load = minimum_bits;

    uint32_t weight = rank_load_le16(ie + 24);
    uint32_t penalty = 0;
    if (load != 0) {
        uint32_t divisor = (uint8_t)(ie[16] + ie[17]);
        if (divisor != 0) {
            uint32_t quotient = load / divisor;
            if (quotient != 0) {
                uint32_t numerator = rank_load_le16(ie + 22);
                if (numerator < weight)
                    numerator = weight;
                penalty = weight * (numerator / quotient);
            }
        }
    }

    int32_t rssi = p[44];
    if (rssi >= 128)
        rssi -= 256;
    return (uint32_t)rssi - penalty;
}
