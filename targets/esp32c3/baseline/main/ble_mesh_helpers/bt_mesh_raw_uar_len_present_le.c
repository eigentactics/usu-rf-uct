/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int bt_mesh_raw_uar_len_present_le(const void *uar)
{
    return (*(const uint8_t *)uar) & 1;
}
