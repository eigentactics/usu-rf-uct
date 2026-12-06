/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t esp_crc8(void *buffer, uint32_t length)
{
    const unsigned char *p = buffer;
    uint32_t crc = 0;

    for (; length != 0; --length) {
        crc ^= *p++;
        for (unsigned int bit = 0; bit < 8; ++bit) {
            uint32_t feedback = crc & 1u;
            crc >>= 1;
            if (feedback)
                crc ^= 0x8cu;
        }
    }

    return crc;
}
