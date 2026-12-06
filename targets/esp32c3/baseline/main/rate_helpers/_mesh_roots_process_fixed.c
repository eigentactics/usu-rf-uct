/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void mesh_roots_process_fixed_part(uint32_t)
    __asm__("_mesh_roots_process_fixed.part.0");

uint32_t _mesh_roots_process_fixed(uint32_t kind, uint32_t arg)
{
    if (kind == 4u)
        mesh_roots_process_fixed_part(arg);

    return 0u;
}
