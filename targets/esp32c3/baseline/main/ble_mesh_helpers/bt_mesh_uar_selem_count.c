/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

uint16_t bt_mesh_uar_selem_count(const void *uar)
{
    const unsigned char *bytes = uar;
    uint16_t flags;

    memcpy(&flags, bytes, sizeof flags);
    if ((flags & 1u) == 0)
        return 0;

    return (uint16_t)(bytes[2] - 1u);
}
