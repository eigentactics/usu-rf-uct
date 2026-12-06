/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern uint16_t bt_mesh_ext_get_le16(const void *src);

bool bt_mesh_raw_uar_valid_le(const uint8_t *raw)
{
    const uint32_t start = (uint32_t)bt_mesh_ext_get_le16(raw) >> 1;

    if (start == 0u)
        return false;

    if ((raw[0] & 1u) == 0u)
        return true;

    const uint32_t count = raw[2];
    return count > 1u && start + count < 0x8001u;
}
