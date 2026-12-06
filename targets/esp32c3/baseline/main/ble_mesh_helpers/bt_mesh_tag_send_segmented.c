/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int bt_mesh_tag_send_segmented(uint32_t arg)
{
    return (int)(arg & UINT32_C(1));
}
