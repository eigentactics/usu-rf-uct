/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t mesh_route_table[80];

extern int32_t esp_mesh_get_child_idx(void *addr);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);

uint32_t mesh_get_subnet_nodes_num(void *addr, void *out,
                                   uint32_t arg2, uint32_t arg3)
{
    (void)arg2;
    (void)arg3;

    if (addr == 0 || out == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                if (log != 0) {
                    mesh_log_timestamp_fn timestamp =
                        (mesh_log_timestamp_fn)osi[85];
                    static const char tag[] = "mesh";
                    uint32_t now = timestamp();

                    log(3u, tag, "I (%d) %s: %s %u null args\n",
                        (int32_t)now, tag, "mesh_route.c",
                        addr == 0 ? 1795u : 1796u);
                }
            }
        }
        return UINT32_C(0x4008);
    }

    int32_t idx = esp_mesh_get_child_idx(addr);
    if (idx < 0 || idx >= g_mesh_ext_cfg[189])
        return UINT32_C(0x4008);

    const uint8_t *entry = mesh_route_table + 2u * (uint32_t)idx;
    uint32_t count = (uint32_t)entry[0] | ((uint32_t)entry[1] << 8);
    *(uint32_t *)out = count;
    return 0;
}
