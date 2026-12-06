/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint16_t bt_mesh_raw_uar_range_end_be(const uint8_t *raw)
{
    uint32_t first = raw[0];
    uint32_t second = raw[1];

    if (first & 0x80u) {
        uint32_t start = ((first & 0x7fu) << 8) | second;
        return (uint16_t)(start + raw[2]);
    }

    return (uint16_t)(((first << 8) | second) + 1u);
}
