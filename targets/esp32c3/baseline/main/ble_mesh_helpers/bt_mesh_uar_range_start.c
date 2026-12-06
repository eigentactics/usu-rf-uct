/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint16_t bt_mesh_uar_range_start(const uint16_t *range)
{
    return (uint16_t)(*range >> 1);
}
