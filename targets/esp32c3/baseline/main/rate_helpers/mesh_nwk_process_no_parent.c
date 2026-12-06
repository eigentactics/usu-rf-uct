/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_mesh_ie[58];
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t MESH_ZERO_ADDR[6];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern void *g_mesh_chain;

extern void mesh_nwk_process_leaf(uint32_t, uint32_t, uint32_t);
extern void esp_wifi_vnd_mesh_set(uint8_t *, void **);
extern uint32_t mesh_nwk_process_allow_switch(uint32_t);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

uint32_t mesh_nwk_process_no_parent(uint32_t arg0, uint32_t arg1)
{
    if (g_mesh_ie[17] != 0) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                if (log != NULL) {
                    mesh_timestamp_fn timestamp = (mesh_timestamp_fn)osi[85];
                    static const char tag[] = "mesh";
                    uint32_t time = timestamp();

                    log(3u, tag,
                        "I (%d) %s: %d[no parent found]delete children, assoc:%d\n",
                        (int32_t)time, tag, 3238, (int)g_mesh_ie[17]);
                }
            }
        }

        mesh_nwk_process_leaf(102u, arg0, arg1);
        g_mesh_ie[17] = 0;
        esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
    }

    if (g_mesh_ext_cfg[5] == 0 && g_mesh_ext_cfg[4] != 0 &&
        ((g_mesh_ext_cfg[196] & 2u) != 0 ||
         (g_mesh_ext_cfg[115] == 0 &&
          memcmp(g_mesh_ext_cfg + 45, MESH_ZERO_ADDR, 6) != 0))) {
        *(uint32_t *)(uintptr_t)arg1 = 6u;
        return 0;
    }

    return mesh_nwk_process_allow_switch(arg1);
}
