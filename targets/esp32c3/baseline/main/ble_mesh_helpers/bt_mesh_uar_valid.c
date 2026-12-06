/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

bool bt_mesh_uar_valid(const void *uar)
{
    const unsigned char *bytes = uar;
    const uint32_t encoded = (uint32_t)bytes[0] | ((uint32_t)bytes[1] << 8);
    const uint32_t start = encoded >> 1;

    if (start == 0)
        return false;

    if ((encoded & 1u) == 0)
        return true;

    const uint32_t count = bytes[2];
    return count > 1u && start + count <= 0x8000u;
}
