/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t esp_mesh_find_conflict_root(uint32_t, uint32_t, uint32_t);
extern uint32_t esp_mesh_add_conflict_root(uint32_t, uint32_t, uint32_t,
                                           uint32_t);

uint32_t mesh_is_new_found_conflict_root(uint32_t roots, uint32_t out,
                                         uint32_t arg2, uint32_t arg3)
{
    if (roots == 0 || out == 0)
        return 0;

    uint32_t found = esp_mesh_find_conflict_root(roots + 4u, arg2, arg3);
    if (found == UINT32_MAX)
        return esp_mesh_add_conflict_root(roots, out, arg2, arg3) == 0;

    *(uint32_t *)(uintptr_t)out = found;
    return 0;
}
