/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *mesh_malloc(size_t size, const char *function, int line);
extern void mesh_free(void *ptr, const char *function, int line);

uint32_t esp_mesh_create_context(uint32_t size)
{
    if (size == 0)
        return 0;

    void *context = mesh_malloc(48, __func__, 43);
    if (context == NULL)
        return 0;

    /* Keep the external memset call rather than inlining the clear. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    clear(context, 0, 48);

    void *buffer = mesh_malloc(size, __func__, 48);
    *(void **)context = buffer;

    if (buffer == NULL) {
        mesh_free(context, __func__, 50);
        return 0;
    }

    return (uint32_t)(uintptr_t)context;
}
