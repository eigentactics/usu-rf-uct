/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

bool bt_mesh_tag_friendship(uint32_t tag)
{
    return ((tag >> 4) & UINT32_C(1)) != 0;
}
