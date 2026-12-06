/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

extern int32_t rom_read_hw_noisefloor(void);

int32_t wDev_GetNoiseFloor(void)
{
    volatile uint8_t *const noise_floor = &wDevCtrl.noise_floor;
    uint8_t value = *noise_floor;

    if (value != 0 && value < 128) {
        uint32_t rounded = (uint32_t)rom_read_hw_noisefloor() + UINT32_C(2);

        /* The logical and arithmetic shifts produce the same stored byte. */
        *noise_floor = (uint8_t)(rounded >> 2);
    }

    value = *noise_floor;
    return value < 128 ? (int32_t)value : (int32_t)value - 256;
}
