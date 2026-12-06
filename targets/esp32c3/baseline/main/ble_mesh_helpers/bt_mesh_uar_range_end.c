/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint16_t bt_mesh_uar_range_end(const void *range)
{
    const unsigned char *bytes = range;
    const unsigned int encoded =
        (unsigned int)bytes[0] | ((unsigned int)bytes[1] << 8);
    const unsigned int start = encoded >> 1;

    return (uint16_t)(start + ((encoded & 1u) ? bytes[2] : 1u));
}
