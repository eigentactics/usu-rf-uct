/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t bt_mesh_tag_immutable_cred(uint32_t tag)
{
    return (tag >> 1) & 1u;
}
