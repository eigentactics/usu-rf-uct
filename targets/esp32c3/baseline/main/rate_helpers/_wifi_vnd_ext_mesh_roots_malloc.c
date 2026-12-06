/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *mesh_malloc(size_t size, const char *function, int line);
extern const char *roots_type2str(uint32_t type);
extern void **g_osi_funcs_p;
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

uint32_t _wifi_vnd_ext_mesh_roots_malloc(uint32_t type, uint32_t size)
{
    typedef uint32_t (*get_free_heap_fn)(void);

    if (type > 3u || size == 0u)
        return 0;

    void *allocation = mesh_malloc(size, "_wifi_vnd_ext_mesh_roots_malloc", 941);
    if (allocation != NULL)
        return (uint32_t)(uintptr_t)allocation;

    const char *type_name = roots_type2str(type);
    get_free_heap_fn get_free_heap =
        (get_free_heap_fn)g_osi_funcs_p[184u / sizeof(void *)];
    uint32_t free_heap = get_free_heap();

    wifi_log(3u, 0x2000u, 1u,
             "%d<malloc>%s fail, size:%d, heap:%d",
             950, type_name, (int)size, (int)free_heap);
    return 0;
}
