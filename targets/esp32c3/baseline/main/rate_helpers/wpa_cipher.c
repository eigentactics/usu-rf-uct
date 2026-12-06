/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t wpa_cipher(const uint8_t *selector, uint8_t *key_length)
{
    uint32_t value = (uint32_t)selector[0]
                   | ((uint32_t)selector[1] << 8)
                   | ((uint32_t)selector[2] << 16)
                   | ((uint32_t)selector[3] << 24);

    switch (value) {
    case 0x00f25000u:
        return 0;
    case 0x01f25000u:
        *key_length = 5;
        return 6;
    case 0x02f25000u:
        return 1;
    case 0x04f25000u:
        return 3;
    case 0x05f25000u:
        *key_length = 13;
        return 6;
    default:
        return 32;
    }
}
