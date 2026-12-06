/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint8_t bt_mesh_raw_uar_selem_count_be(const void *data)
{
    const unsigned char *bytes = data;

    if ((bytes[0] & 0x80u) == 0u)
        return 0;

    return (uint8_t)(bytes[2] - 1u);
}
