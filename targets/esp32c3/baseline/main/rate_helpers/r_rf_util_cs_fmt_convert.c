/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_rf_util_cs_fmt_convert(uint32_t format)
{
    static const uint8_t formats[29] = {
         0,  1,  2,  3,  4, 14,  5,  6,
         7,  8, 14, 14,  9, 10, 14, 14,
        14, 14, 14, 14, 14, 14, 14, 14,
        14, 14, 11, 12, 13
    };
    uint32_t index = (uint8_t)(format - 2u);

    return index < 29u ? formats[index] : 14u;
}
