/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **g_osi_funcs_p;

uint32_t mesh_malloc(uint32_t size)
{
    typedef void *(*alloc_fn)(size_t);
    alloc_fn allocate = (alloc_fn)g_osi_funcs_p[360 / 4];
    void *ptr = allocate((size_t)size);

    if (ptr != NULL) {
        memset(ptr, 0, (size_t)size);
    }

    return (uint32_t)(uintptr_t)ptr;
}
