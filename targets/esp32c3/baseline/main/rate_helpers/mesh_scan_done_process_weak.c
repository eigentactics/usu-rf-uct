/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_last_parent[116];
extern uint8_t g_mesh_last_parent_ie[58];
extern void *g_mesh_last_parent_chain;
extern uint32_t g_mesh_topology;
extern uint16_t g_mesh_max_layer;
extern uint8_t g_mesh_cfg_switch_parent[20];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t is_mesh_last_parent(void *);
extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef int32_t alias_i32 __attribute__((__may_alias__));

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

uint32_t mesh_scan_done_process_weak(void *record, void *arg1,
                                    void *arg2, void *arg3)
{
    const uint8_t *scan = record;
    const uint8_t *ie = (const uint8_t *)(uintptr_t)
        *(const volatile alias_u32 *)(scan + 92);
    uint8_t *chain = (uint8_t *)&g_mesh_last_parent_chain;

    (void)arg1;
    (void)arg2;
    (void)arg3;

    if (!is_mesh_last_parent(record))
        return 0;

    mesh_copy(g_mesh_last_parent, scan, 6);

    uint32_t topology = g_mesh_topology;
    uint16_t max_layer = g_mesh_max_layer;
    if (topology == 0) {
        uint8_t layer = ie[15];
        g_mesh_last_parent_ie[14] = (uint8_t)(max_layer - layer);
        g_mesh_last_parent_ie[15] = layer;
    } else {
        uint16_t layer = *(const alias_u16 *)(scan + 102);
        *(alias_u16 *)(chain + 0) = (uint16_t)(max_layer - layer);
        *(alias_u16 *)(chain + 2) = layer;
    }
    g_mesh_last_parent_ie[17] = ie[17];

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            if (log != NULL) {
                static const char tag[] = "mesh";
                static const char format[] =
                    "I (%d) %s: %d<scan>parent layer:%d, rssi:%d, "
                    "assoc:%d(cnx rssi threshold:%d)\n";

                uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
                int layer = g_mesh_topology == 0
                    ? g_mesh_last_parent_ie[15]
                    : *(const alias_u16 *)(chain + 2);
                int threshold = *(const alias_i32 *)(g_mesh_cfg_switch_parent + 4);
                int rssi = (int8_t)scan[44];
                int assoc = g_mesh_last_parent_ie[17];

                log(3, tag, format, (int32_t)timestamp, tag, 0x174e,
                    layer, rssi, assoc, threshold);
            }
        }
    }

    return 0;
}
