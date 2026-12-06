/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int32_t phy_get_noise_floor(void);

uint32_t phy_get_rssi(void)
{
    int32_t noise_floor = phy_get_noise_floor();
    volatile const uint32_t *const rssi = (volatile const uint32_t *)(uintptr_t)0x6001c06cu;

    // Xtensa GCC implements this signed right shift as an arithmetic shift.
    int32_t sum = (noise_floor >> 2) + (int32_t)((*rssi >> 8) & 0xffu);
    return (uint32_t)(int32_t)(int16_t)sum;
}
