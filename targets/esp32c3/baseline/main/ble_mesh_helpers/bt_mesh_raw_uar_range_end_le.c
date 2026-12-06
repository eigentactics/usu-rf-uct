/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t bt_mesh_ext_get_le16(const uint8_t *src);

uint16_t bt_mesh_raw_uar_range_end_le(const uint8_t *raw)
{
    unsigned int has_offset = raw[0] & 1u;
    uint16_t start = bt_mesh_ext_get_le16(raw) >> 1;

    return (uint16_t)(start + (has_offset ? raw[2] : 1u));
}
