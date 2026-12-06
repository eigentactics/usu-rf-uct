/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t one_bits[];

uint32_t r_co_nb_good_le_channels(uint32_t address)
{
    const uint8_t *map = (const uint8_t *)(uintptr_t)address;
    uint8_t count = 0;

    for (int i = 4; i >= 0; --i) {
        uint8_t byte = map[i];
        count = (uint8_t)(count + one_bits[byte & 0x0fu]
                                + one_bits[byte >> 4]);
    }

    return count;
}
