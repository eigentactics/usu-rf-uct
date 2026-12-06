/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

bool bt_mesh_raw_uar_len_present_be(const uint8_t *raw)
{
    return raw[0] >> 7;
}
