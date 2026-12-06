/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t phy_set_mac_data(uint32_t addr, uint32_t data)
{
    volatile unsigned char *dst = (volatile unsigned char *)(uintptr_t)addr;

    dst[0] = (unsigned char)data;
    dst[1] = (unsigned char)(data >> 8);
    dst[2] = (unsigned char)(data >> 16);
    dst[3] = (unsigned char)(data >> 24);

    return addr;
}
