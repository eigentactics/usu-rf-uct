/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t skip_ipv6_header_and_extensions(uint32_t packet_addr,
                                         uint32_t packet_length,
                                         uint32_t next_header_out_addr)
{
    if (packet_length < 40u) {
        return 0;
    }

    uint16_t remaining = (uint16_t)(packet_length - 40u);
    uint8_t next_header =
        *(const uint8_t *)(uintptr_t)(packet_addr + 6u);
    uint32_t cursor = packet_addr + 40u;

    for (;;) {
        if (next_header == 6u || next_header == 17u || next_header == 58u) {
            *(uint8_t *)(uintptr_t)next_header_out_addr = next_header;
            return cursor;
        }

        if (remaining < 8u) {
            return 0;
        }

        uint32_t extension_length =
            ((uint32_t)*(const uint8_t *)(uintptr_t)(cursor + 1u) + 1u) * 8u;
        if (extension_length > remaining) {
            return 0;
        }

        remaining = (uint16_t)(remaining - extension_length);
        next_header = *(const uint8_t *)(uintptr_t)cursor;
        cursor += extension_length;
    }
}
