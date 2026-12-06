/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint16_t rx11NRate2AMPDULimit(uint8_t rate)
{
    static const uint16_t limits[16] = {
        6490, 9600, 19200, 25600, 43200, 50000, 57600, 65535,
        6490, 9600, 19200, 25600, 43200, 50000, 57600, 65535
    };
    const uint8_t index = (uint8_t)(rate - 16);

    return index < 16 ? limits[index] : 0;
}
