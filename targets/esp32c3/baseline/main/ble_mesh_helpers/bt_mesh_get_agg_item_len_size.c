/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t bt_mesh_get_agg_item_len_size(const uint8_t *data)
{
    return (data[0] & 1u) + 1u;
}
