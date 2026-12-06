/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t RealQGet(uint32_t queue)
{
    static const uint8_t mapping[27] = {
        9, 10, 11, 0, 0, 0, 0, 0, 0, 0,
        1, 2, 3, 4, 5, 6, 7, 0, 0, 0,
        1, 2, 3, 4, 5, 6, 7
    };
    uint32_t index = queue - 1u;

    return index < 27u ? mapping[index] : 0u;
}
