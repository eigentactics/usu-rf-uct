/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int bt_mesh_raw_uar_size_be(const void *raw)
{
    return 2 + ((*(const uint8_t *)raw & 0x80u) != 0);
}
