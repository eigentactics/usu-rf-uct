/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t g_mesh_max_layer;
extern uint8_t g_mesh_ie[58];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern void *g_mesh_chain;

extern void mesh_nwk_process_leaf(uint32_t, uint32_t, uint32_t);
extern void esp_wifi_vnd_mesh_set(uint8_t *, void **);
extern void esp_mesh_parent_reselect(uint32_t, uint32_t);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char mesh_tag[] = "mesh";

uint32_t mesh_nwk_check_layer(uint32_t layer, uint32_t arg1, uint32_t arg2)
{
    const volatile uint16_t *const max_layer = &g_mesh_max_layer;

    if (layer < *max_layer)
        return 0;

    if (g_mesh_ie[17] != 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                if (log != 0) {
                    uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
                    log(3, mesh_tag,
                        "I (%d) %s: %d[leaf]delete children, assoc:%d\n",
                        timestamp, mesh_tag, 2431, (int)g_mesh_ie[17]);
                }
            }
        }

        mesh_nwk_process_leaf(102, arg1, arg2);
        g_mesh_ie[17] = 0;
        esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
    }

    if (layer > *max_layer) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                if (log != 0) {
                    uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
                    log(3, mesh_tag,
                        "I (%d) %s: %d[leaf]looking for a new parent, "
                        "[L:%d]max:%d, try layer:%d\n",
                        timestamp, mesh_tag, 2437, layer, (int)*max_layer, 2);
                }
            }
        }

        esp_mesh_parent_reselect(48, 2);
    }

    return 0;
}
