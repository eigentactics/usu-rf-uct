/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_quick_funcs[];
extern void *mesh_memset(void *, int, size_t) __asm__("memset");

uint32_t esp_mesh_quick_funcs_deinit(void)
{
    return (uint32_t)(uintptr_t)mesh_memset(esp_mesh_quick_funcs, 0, 176);
}
