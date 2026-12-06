/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

size_t bt_mesh_uar_size(const uint16_t *header)
{
    return 2u + (*header & 1u);
}
