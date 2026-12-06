/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_net80211_data_init;
extern uint8_t s_wifi_nvs[];
extern uint8_t *g_wifi_nvs;
extern uint8_t gScanStruct[];
extern uint8_t gChmCxt[];
extern uint8_t g_ic[];
extern uint8_t g_hmac_cnt[];
extern uint8_t s_tx_cacheq[];
extern uint8_t g_mac_sleep_en;
extern uint8_t esp_mesh_quick_funcs[];
extern uint32_t g_mesh_init_ps_type;
extern uint8_t g_mesh_is_started;
extern uint8_t g_mesh_is_root;
extern uint8_t g_mesh_topology;

extern void *g_scan;
extern void *g_chm;
extern void *g_ic_ptr;
extern void *g_hmac_cnt_ptr;
extern void *g_tx_cacheq_ptr;
extern void *g_mac_sleep_en_ptr;
extern void *g_esp_mesh_quick_funcs_ptr;
extern void *g_mesh_init_ps_type_ptr;
extern void *g_mesh_is_started_ptr;
extern void *g_mesh_is_root_ptr;
extern void *g_mesh_topology_ptr;

void net80211_data_ptr_init(void)
{
    if (s_net80211_data_init != 0)
        return;

    g_wifi_nvs = s_wifi_nvs;
    g_scan = gScanStruct;
    g_chm = gChmCxt;
    g_ic_ptr = g_ic;
    g_hmac_cnt_ptr = g_hmac_cnt;
    g_tx_cacheq_ptr = s_tx_cacheq;
    g_mac_sleep_en_ptr = &g_mac_sleep_en;
    g_esp_mesh_quick_funcs_ptr = esp_mesh_quick_funcs;
    g_mesh_init_ps_type_ptr = &g_mesh_init_ps_type;
    g_mesh_is_started_ptr = &g_mesh_is_started;
    g_mesh_is_root_ptr = &g_mesh_is_root;
    g_mesh_topology_ptr = &g_mesh_topology;
    s_net80211_data_init = 1;
}
