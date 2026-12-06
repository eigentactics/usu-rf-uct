/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_mesh_parent_candidate[184];
extern void *mesh_memset(void *, int, size_t) __asm__("memset");

uint32_t mesh_clear_parent_candidate(void)
{
    mesh_memset(s_mesh_parent_candidate, 0, sizeof s_mesh_parent_candidate);
    return 0;
}
