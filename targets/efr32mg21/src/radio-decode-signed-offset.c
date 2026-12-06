/*
 * Reconstructed EFR32xG21 RAIL signed sequencer offset decoder.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

int32_t sli_rail_d0c1b6aa0db6742c099aa9a06dbabf70(uint16_t encoded)
{
    int32_t value = (int16_t)encoded >> 6;
    if (value == -512) {
        return value;
    }
    value -= 200;
    return value < -511 ? -511 : value;
}
