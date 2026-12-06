/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_mesh_topology;
extern void **g_osi_funcs_p;

extern void *mesh_malloc(size_t size, const char *function, int line);
extern void esp_mesh_tx_tid_flush(void);

typedef uint32_t (*osi_query_fn)(void);
typedef void (*osi_log_fn)(unsigned level, const char *tag,
                           const char *format, ...);

uint32_t mesh_malloc_rmv_announcement(uint32_t size_out, uint32_t count)
{
    static const char function[] = "mesh_malloc_rmv_announcement";
    static const char file_and_tag[] = "mesh_route.c\0\0\0\0mesh";
    static const char format[] =
        "W (%d) %s: [%s,%d] %d<alloc>fail, %s, remove announce, size:%d, heap:%d\n";
    const char *const tag = file_and_tag + 16;

    uint16_t size = (uint16_t)(count * 6u +
                              (g_mesh_topology == 0 ? 153u : 10u));
    if (size_out != 0)
        *(uint16_t *)(uintptr_t)size_out = size;

    void *allocation = mesh_malloc(size, function, 598);
    if (allocation != NULL)
        return (uint32_t)(uintptr_t)allocation;

    void **osi = g_osi_funcs_p;
    if (osi != NULL) {
        osi_log_fn log_write = (osi_log_fn)osi[83];
        if (log_write != NULL) {
            uint32_t timestamp = ((osi_query_fn)osi[85])();
            const char *topology = g_mesh_topology == 0 ? "tree" : "chain";
            uint32_t heap = ((osi_query_fn)g_osi_funcs_p[46])();

            log_write(2u, tag, format, (int)timestamp, tag, file_and_tag,
                      600, 600, topology, (int)size, (int)heap);
        }
    }

    esp_mesh_tx_tid_flush();
    return 0;
}
