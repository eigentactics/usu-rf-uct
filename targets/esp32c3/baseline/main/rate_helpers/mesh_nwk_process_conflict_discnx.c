/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_ie[58];
extern void *g_mesh_chain;
extern uint32_t g_mesh_self_organized;

extern void mesh_nwk_process_leaf(uint32_t, void *, void *);
extern void esp_wifi_vnd_mesh_set(uint8_t *, void **);
extern void esp_mesh_sta_disconnect(const char *, uint32_t);
extern void esp_mesh_parent_reselect(uint32_t, uint32_t);

/* Retail forwards its entry a1/a2 untouched to mesh_nwk_process_leaf (+0x1e). */
uint32_t mesh_nwk_process_conflict_discnx(uint32_t arg, void *rec, void *ctx)
{
    if (g_mesh_ie[17] != 0) {
        mesh_nwk_process_leaf(104, rec, ctx);
        g_mesh_ie[17] = 0;
        esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
    }

    if (*(const unsigned char *)&g_mesh_self_organized == 0)
        esp_mesh_sta_disconnect(__func__, 0xA91);
    else
        esp_mesh_parent_reselect(arg, 255);

    return 0;
}
