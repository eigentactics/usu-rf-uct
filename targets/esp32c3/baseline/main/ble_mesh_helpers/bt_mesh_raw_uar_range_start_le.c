/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t bt_mesh_ext_get_le16(const void *src);

uint16_t bt_mesh_raw_uar_range_start_le(const void *src)
{
    return (uint16_t)(bt_mesh_ext_get_le16(src) >> 1);
}
