/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

bool bt_mesh_raw_uar_valid_be(const uint8_t *raw)
{
    const volatile uint8_t *bytes = raw;
    const uint32_t first = bytes[0];
    const uint32_t second = bytes[1];
    const uint32_t start = ((first & 0x7fu) << 8) | second;

    if (start == 0u)
        return false;

    if ((first & 0x80u) == 0u)
        return true;

    const uint32_t count = bytes[2];
    return count > 1u && start + count <= 0x8000u;
}
