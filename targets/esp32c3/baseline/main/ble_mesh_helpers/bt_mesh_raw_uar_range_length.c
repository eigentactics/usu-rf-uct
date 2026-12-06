/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint8_t bt_mesh_raw_uar_range_length(const void *range)
{
    return ((const unsigned char *)range)[2];
}
