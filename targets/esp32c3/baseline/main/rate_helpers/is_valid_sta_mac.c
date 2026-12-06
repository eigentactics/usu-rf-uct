/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int is_valid_sta_mac(const uint8_t *mac)
{
    const volatile uint8_t *bytes = mac;
    int all_zero = 1;
    int all_ff = 1;

    for (unsigned int i = 0; i < 6; ++i) {
        uint8_t byte = bytes[i];

        if (byte != 0)
            all_zero = 0;
        if (byte != 0xff)
            all_ff = 0;
    }

    if (all_zero || all_ff)
        return 0;

    return (bytes[0] & 1u) == 0;
}
