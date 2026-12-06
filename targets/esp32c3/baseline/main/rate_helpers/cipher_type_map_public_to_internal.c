/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint8_t cipher_type_map_public_to_internal(uint32_t cipher)
{
    static const uint8_t map[12] = {
        0, 7, 8, 1, 3, 32, 9, 10, 11, 12, 13, 14
    };

    return cipher < 12u ? map[cipher] : 32u;
}
