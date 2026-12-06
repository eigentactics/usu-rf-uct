/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern uint16_t bt_mesh_ext_get_le16(const uint8_t *src);

bool bt_mesh_raw_uar_overlap_le(const uint8_t *first, const uint8_t *second)
{
    const uint32_t first_start = bt_mesh_ext_get_le16(first) >> 1;
    uint32_t first_delta = 0;

    if (first[0] & 1u) {
        first_delta = (uint8_t)(first[2] - 1);
    }

    const uint32_t second_start = bt_mesh_ext_get_le16(second) >> 1;
    uint32_t second_delta = 0;

    if (second[0] & 1u) {
        second_delta = (uint8_t)(second[2] - 1);
    }

    return second_start + second_delta >= first_start &&
           first_start + first_delta >= second_start;
}
