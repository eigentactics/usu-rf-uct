/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t mesh_route_table[80];

extern int esp_mesh_get_child_idx(void *child);

typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

static const char mesh_route_log_strings[] =
    "mesh_route.c\0\0\0\0"
    "mesh\0\0\0\0"
    "I (%d) %s: %s %u null args\n";

static void log_null_argument(unsigned line)
{
    if (g_log_level <= 2u)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return;

    mesh_log_write_fn write_log = (mesh_log_write_fn)osi[83];
    if (write_log == NULL)
        return;

    mesh_log_timestamp_fn timestamp = (mesh_log_timestamp_fn)osi[85];
    uint32_t now = timestamp();
    const char *tag = mesh_route_log_strings + 16;
    write_log(3u, tag, mesh_route_log_strings + 24,
              (int32_t)now, tag, mesh_route_log_strings, line);
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t mesh_get_subnet_nodes_list(void *child, void *nodes,
                                    uint32_t limit, uint32_t unused)
{
    (void)unused;

    if (child == NULL) {
        log_null_argument(1811u);
        return 0x4008u;
    }
    if (nodes == NULL) {
        log_null_argument(1812u);
        return 0x4008u;
    }
    if (limit == 0)
        return 0x4008u;

    int idx = esp_mesh_get_child_idx(child);
    if (idx < 0 || idx >= g_mesh_ext_cfg[189])
        return 0x4008u;

    uint32_t entry = (uint32_t)idx;
    uint32_t source = load_le32(mesh_route_table + 40u + 4u * entry);
    if (source == 0)
        return 0;

    const uint8_t *count_bytes = mesh_route_table + 2u * entry;
    uint32_t count = (uint32_t)count_bytes[0] |
                     ((uint32_t)count_bytes[1] << 8);
    if (count == 0)
        return 0;

    if ((int32_t)limit < (int32_t)count)
        count = limit;

    memcpy(nodes, (const void *)(uintptr_t)source, (size_t)(count * 6u));
    return 0;
}
