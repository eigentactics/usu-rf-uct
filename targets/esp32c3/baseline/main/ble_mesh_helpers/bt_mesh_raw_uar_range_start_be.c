/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint16_t bt_mesh_raw_uar_range_start_be(const uint8_t *raw)
{
    return (uint16_t)(((raw[0] & 0x7fu) << 8) | raw[1]);
}
