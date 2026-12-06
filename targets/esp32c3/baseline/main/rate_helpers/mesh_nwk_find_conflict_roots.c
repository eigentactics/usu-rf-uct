/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t mesh_nwk_find_conflict_roots_part_0(uint32_t, uint32_t)
    __asm__("mesh_nwk_find_conflict_roots.part.0");

uint32_t mesh_nwk_find_conflict_roots(uint32_t arg0, uint32_t arg1)
{
    if (arg0 == 0 || arg1 == 0)
        return UINT32_MAX;

    return mesh_nwk_find_conflict_roots_part_0(arg0, arg1);
}
