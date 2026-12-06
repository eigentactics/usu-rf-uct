/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t sc_zero_ssid(uint32_t address)
{
    const unsigned char *ssid = (const unsigned char *)(uintptr_t)address;

    for (unsigned int i = 0; i < 33; ++i) {
        if (ssid[i] != 0)
            return 0;
    }

    return 1;
}
