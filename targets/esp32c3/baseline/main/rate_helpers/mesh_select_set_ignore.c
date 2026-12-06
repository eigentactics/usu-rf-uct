/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t g_mesh_max_layer;
extern uint32_t g_mesh_topology;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

uint32_t mesh_select_set_ignore(void *list, void *keep_router,
                                uint32_t ignored_count_addr, uint32_t unused)
{
    static const char tag[] = "mesh";
    static const char format[] =
        "I (%d) %s: [router]%s, rssi:%d, free/total:%d/%d\n";

    const volatile uint8_t *header = list;
    uintptr_t node_addr;
    uintptr_t router_addr = 0;
    volatile alias_u32 *ignored_count;

    (void)unused;

    if (header == 0)
        return 0;

    node_addr = *(const volatile alias_u32 *)header;
    if (node_addr == 0 || header[4] == 0 || ignored_count_addr == 0)
        return 0;

    ignored_count = (volatile alias_u32 *)(uintptr_t)ignored_count_addr;
    *ignored_count = 0;
    const uint16_t max_layer = *(const volatile uint16_t *)&g_mesh_max_layer;

    do {
        volatile uint8_t *node = (volatile uint8_t *)node_addr;
        uint32_t topology = *(const volatile uint32_t *)&g_mesh_topology;
        uintptr_t ie_addr = *(const volatile alias_u32 *)(node + 92);
        int ignore;

        if (topology != 0 && ie_addr == 0) {
            ignore = keep_router != 0;
            if (!ignore)
                router_addr = node_addr;
        } else {
            const volatile uint8_t *ie = (const volatile uint8_t *)ie_addr;
            uint32_t layer = topology == 0
                ? ie[15]
                : *(const volatile alias_u16 *)(node + 102);

            ignore = (ie[30] & 8u) != 0 || layer >= max_layer;
        }

        if (ignore) {
            uint32_t count = *ignored_count;
            node[108] = 1;
            *ignored_count = count + 1u;
        }

        node_addr = *(const volatile alias_u32 *)(node + 112);
    } while (node_addr != 0);

    if (router_addr != 0 && g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            mesh_log_fn log_write = (mesh_log_fn)osi[83];
            if (log_write != 0) {
                uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
                int total = header[4];
                int rssi = *(const volatile int8_t *)(router_addr + 44u);
                uint32_t count = *ignored_count;

                log_write(3u, tag, format, (int)timestamp, tag,
                          (const char *)(router_addr + 6u), rssi,
                          (int)count, total);
            }
        }
    }

    uint32_t count = *ignored_count;
    return count + 1u == header[4] ? (uint32_t)router_addr : 0u;
}
