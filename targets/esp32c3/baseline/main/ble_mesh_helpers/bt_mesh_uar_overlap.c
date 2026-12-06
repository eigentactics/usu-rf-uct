/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

bool bt_mesh_uar_overlap(const void *first, const void *second)
{
    const unsigned char *a = first;
    const unsigned char *b = second;

    unsigned a_word = (unsigned)a[0] | ((unsigned)a[1] << 8);
    unsigned a_start = a_word >> 1;
    unsigned a_extent = (a_word & 1u) ? (uint8_t)(a[2] - 1u) : 0u;

    unsigned b_word = (unsigned)b[0] | ((unsigned)b[1] << 8);
    unsigned b_start = b_word >> 1;
    unsigned b_extent = (b_word & 1u) ? (uint8_t)(b[2] - 1u) : 0u;

    return b_start + b_extent >= a_start &&
           a_start + a_extent >= b_start;
}
