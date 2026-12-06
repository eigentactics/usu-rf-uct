/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

bool bt_mesh_raw_uar_overlap_be(const uint8_t *a, const uint8_t *b)
{
    unsigned a_hi = a[0];
    unsigned a_start = ((a_hi & 0x7fu) << 8) | a[1];
    unsigned a_offset = 0;

    if (a_hi & 0x80u)
        a_offset = (uint8_t)(a[2] - 1u);

    unsigned b_hi = b[0];
    unsigned b_start = ((b_hi & 0x7fu) << 8) | b[1];
    unsigned b_offset = 0;

    if (b_hi & 0x80u)
        b_offset = (uint8_t)(b[2] - 1u);

    return b_start + b_offset >= a_start &&
           a_start + a_offset >= b_start;
}
