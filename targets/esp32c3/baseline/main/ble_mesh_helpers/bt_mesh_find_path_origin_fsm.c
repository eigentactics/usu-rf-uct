/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *find_path_origin_fsm(void *sub, uint32_t dst);

void *bt_mesh_find_path_origin_fsm(void *sub, uint32_t dst)
{
    return find_path_origin_fsm(sub, dst);
}
