/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint16_t bt_mesh_get_agg_item_len(const uint8_t *data)
{
    const unsigned int first = data[0];

    if ((first & 1u) == 0u) {
        return (uint16_t)((first >> 1) + 1u);
    }

    return (uint16_t)(((first >> 1) | ((unsigned int)data[1] << 7)) + 2u);
}
