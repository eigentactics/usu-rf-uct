/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t s_sta_cnx_times;
extern uint8_t g_is_wifi_connected;
extern uint8_t g_mesh_ie[58];
extern void *g_mesh_chain;
extern uint32_t g_mesh_topology;
extern uint32_t g_mesh_is_root;

extern int32_t esp_wifi_ap_get_sta_list(void *);
extern void esp_wifi_vnd_mesh_set(void *, void *);
extern int32_t esp_mesh_get_child_num(void);
extern void route_announce_timer_stop(void);
extern void route_announce_timeout_process(void);

/* Preserve the external call rather than allowing builtin expansion. */
extern void *mesh_child_memset(void *, int, size_t) __asm__("memset");

struct mesh_child_sta_list {
    uint32_t entries[15][3];
    int32_t count;
};

_Static_assert(sizeof(struct mesh_child_sta_list) == 184, "station list size");
_Static_assert(offsetof(struct mesh_child_sta_list, count) == 180,
               "station count offset");

uint32_t mesh_nwk_process_child_event(uint32_t event, uint32_t arg)
{
    if (event != 15u && event != 16u) {
        if (event != 3u || s_sta_cnx_times == 0u)
            return UINT32_MAX;
    }

    struct mesh_child_sta_list list;
    mesh_child_memset(&list, 0, sizeof list);
    (void)esp_wifi_ap_get_sta_list(&list);

    uint8_t mesh_children = 0;
    for (int32_t i = 0; i < list.count; ++i) {
        if (list.entries[i][1] & UINT32_C(0x80000000))
            ++mesh_children;
    }

    if (g_mesh_ie[17] != mesh_children) {
        g_mesh_ie[17] = mesh_children;
        esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
    }

    if (event == 15u && arg != 0u)
        return 0;

    int32_t child_count = 0;
    if (g_mesh_topology == 0u)
        child_count = esp_mesh_get_child_num();

    if (g_is_wifi_connected != 0u &&
        *(const unsigned char *)&g_mesh_is_root == 0u &&
        child_count == 0) {
        route_announce_timeout_process();
    } else {
        route_announce_timer_stop();
    }

    return 0;
}
