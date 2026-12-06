/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void mesh_parse_conflict_roots_ie(uint32_t, uint32_t, uint32_t);

uint32_t esp_mesh_parse_conflict_roots_ie(uint32_t arg0, uint32_t arg1,
                                         uint32_t roots_addr)
{
    if (arg0 == 0 || arg1 == 0 || roots_addr == 0)
        return UINT32_MAX;

    const volatile uint32_t *roots =
        (const volatile uint32_t *)(uintptr_t)roots_addr;

    mesh_parse_conflict_roots_ie(arg0, roots[0], arg1);
    mesh_parse_conflict_roots_ie(arg0, roots[1], arg1);
    mesh_parse_conflict_roots_ie(arg0, roots[2], arg1);
    mesh_parse_conflict_roots_ie(arg0, roots[3], arg1);

    return 0;
}
