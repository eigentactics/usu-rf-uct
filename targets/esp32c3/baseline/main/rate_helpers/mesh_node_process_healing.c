/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint16_t s_mesh_last_layer;
extern uint32_t s_sta_cnx_times;

extern uint32_t esp_mesh_is_roots_found(void);
extern void esp_mesh_revote_root(uint32_t, uint32_t);
extern void mesh_nwk_process_rootless(uint32_t);

typedef uint32_t (*mesh_log_timestamp_fn)(uint32_t);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

uint32_t mesh_node_process_healing(uint32_t reason, uint32_t mode,
                                   uint32_t result_addr)
{
    if (result_addr == 0) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                mesh_log_write_fn log_write =
                    (mesh_log_write_fn)osi[332 / 4];
                if (log_write != 0) {
                    static const char tag[] = "mesh";
                    mesh_log_timestamp_fn timestamp =
                        (mesh_log_timestamp_fn)osi[340 / 4];
                    uint32_t now = timestamp(0x4008u);
                    log_write(3u, tag, "I (%d) %s: %s %u null args\n",
                              (int32_t)now, tag, "mesh_parent.c", 3193u);
                }
            }
        }
        return 0x4008u;
    }

    volatile uint16_t *last_layer = &s_mesh_last_layer;
    if (mode == 0) {
        *last_layer = 0;
    } else if (mode == 2u && s_sta_cnx_times != 0 && reason != 102u) {
        uint32_t roots_found = esp_mesh_is_roots_found();
        if (roots_found == 0) {
            esp_mesh_revote_root(roots_found, 2u);
            *(uint8_t *)(uintptr_t)result_addr = 1;
            mesh_nwk_process_rootless(1u);
        }
    }

    uint16_t layer = *last_layer;
    *last_layer = layer != 0 ? (uint16_t)(layer - 1u) : 0;
    return 0;
}
