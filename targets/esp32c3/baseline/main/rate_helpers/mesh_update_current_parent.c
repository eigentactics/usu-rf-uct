/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_current_parent[92];
extern uint8_t g_mesh_last_parent[116];
extern uint8_t g_mesh_last_parent_ie[58];
extern void *g_mesh_last_parent_chain;
extern uint32_t g_mesh_topology;
extern uint16_t g_mesh_max_layer;

/* Keep the four copies as calls to the external memcpy symbol. */
extern void *parent_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef uint32_t (*timestamp_fn)(uint32_t);
typedef void (*log_fn)(unsigned, const char *, const char *, ...);

uint32_t mesh_update_current_parent(void *parent, void *arg1,
                                    void *arg2, void *arg3)
{
    (void)arg1;
    (void)arg2;
    (void)arg3;

    if (parent == NULL) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                log_fn log = (log_fn)osi[83];
                if (log != NULL) {
                    static const char tag[] = "mesh";
                    uint32_t stamp = ((timestamp_fn)osi[85])(0x4008u);
                    log(3u, tag, "I (%d) %s: %s %u null args\n",
                        stamp, tag, "mesh_parent.c", 0x1900u);
                }
            }
        }
        return 0x4008u;
    }

    const uint8_t *src = parent;

    parent_memcpy(g_mesh_current_parent, src, 6);
    parent_memcpy(g_mesh_current_parent + 6, src + 6, 32);
    uint32_t word = *(const alias_u32 *)(src + 48);
    uint8_t rssi = src[44];
    *(alias_u32 *)(g_mesh_current_parent + 48) = word;
    g_mesh_current_parent[44] = rssi;

    parent_memcpy(g_mesh_last_parent, src, 6);
    parent_memcpy(g_mesh_last_parent + 6, src + 6, 32);
    const uint8_t *ie = (const uint8_t *)(uintptr_t)
        *(const alias_u32 *)(src + 92);
    g_mesh_last_parent[44] = rssi;

    if (ie != NULL) {
        uint32_t topology = g_mesh_topology;
        uint16_t max_layer = g_mesh_max_layer;
        if (topology == 0u) {
            uint8_t layer = ie[15];
            g_mesh_last_parent_ie[14] = (uint8_t)(max_layer - layer);
            g_mesh_last_parent_ie[15] = layer;
        } else {
            uint16_t layer = *(const alias_u16 *)(src + 102);
            uint8_t *chain = (uint8_t *)&g_mesh_last_parent_chain;
            *(alias_u16 *)(chain + 0) = (uint16_t)(max_layer - layer);
            *(alias_u16 *)(chain + 2) = layer;
        }
        g_mesh_last_parent_ie[17] = ie[17];
    }

    return 0u;
}
