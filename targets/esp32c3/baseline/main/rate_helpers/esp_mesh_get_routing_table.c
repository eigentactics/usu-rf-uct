/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_self_sta_addr[6];
extern uint8_t g_mesh_conn[712];
extern uint8_t mesh_route_table[80];
extern void *mesh_conn_mutex;

extern int esp_mesh_get_routing_table_size(void);
extern void mesh_mutex_lock(void *, const char *, unsigned);
extern void mesh_mutex_unlock(void *, const char *, unsigned);

/* Keep the calls to the external memcpy, including fixed-size copies. */
extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static const char route_log_strings[] __attribute__((__aligned__(4))) =
    "mesh_route.c\0\0\0\0"
    "mesh\0\0\0\0"
    "I (%d) %s: %s %u null args\n";

static const char not_started_format[] = "I (%d) %s: mesh is not started\n";
static const char route_function_name[] = "esp_mesh_get_routing_table";

static void log_route_error(int not_started)
{
    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return;

    mesh_log_fn log = (mesh_log_fn)osi[83];
    if (log == NULL)
        return;

    mesh_timestamp_fn timestamp = (mesh_timestamp_fn)osi[85];
    uint32_t now = timestamp();
    const char *tag = route_log_strings + 16;

    if (not_started)
        log(3, tag, not_started_format, now, tag);
    else
        log(3, tag, route_log_strings + 24, now, tag,
            route_log_strings, 1756u);
}

uint32_t esp_mesh_get_routing_table(void *table, void *table_bytes,
                                   uint32_t count_address, uint32_t unused)
{
    (void)unused;

    if (!g_is_mesh_started) {
        log_route_error(1);
        return 0x4004u;
    }

    if (table == NULL) {
        log_route_error(0);
        return 0x4008u;
    }

    uint32_t required = (uint32_t)esp_mesh_get_routing_table_size() * 6u;
    if ((uint32_t)(uintptr_t)table_bytes < required)
        return 0x4008u;

    uint8_t *out = table;
    mesh_copy(out, g_mesh_self_sta_addr, 6);
    mesh_mutex_lock(mesh_conn_mutex, route_function_name, 1769u);
    out += 6;

    uint16_t descendants = 0;
    uint8_t children = 0;

    for (unsigned i = 0; i < 10; ++i) {
        const uint8_t *conn = g_mesh_conn + 64u * i;
        if ((*(const alias_u16 *)(conn + 6) & 1u) == 0)
            continue;

        mesh_copy(out, conn, 6);
        out += 6;

        const alias_u16 *count =
            (const alias_u16 *)(mesh_route_table + 2u * i);
        uint16_t n = *count;
        uint32_t source =
            *(const alias_u32 *)(mesh_route_table + 40u + 4u * i);
        ++children;
        mesh_copy(out, (const void *)(uintptr_t)source, 6u * n);

        n = *count;
        descendants = (uint16_t)(descendants + n);
        out += 6u * n;
    }

    mesh_mutex_unlock(mesh_conn_mutex, route_function_name, 1783u);

    if (count_address != 0) {
        *(alias_u32 *)(uintptr_t)count_address =
            (uint32_t)(uint16_t)(descendants + children) + 1u;
    }

    return 0;
}
