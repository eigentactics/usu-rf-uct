/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_conn[712];
extern uint8_t mesh_nwk_mbox[12];
extern uint8_t s_mesh_rcandidate[10];
extern uint8_t s_rssi_backoff_times;
extern uint8_t s_layer_backoff_times;
extern uint32_t s_vote_ps_times;
extern uint32_t s_vote_scan_times;
extern uint8_t s_mesh_running_channel;
extern uint8_t g_is_wifi_connecting;
extern uint8_t g_is_wifi_disconnecting;
extern uint32_t s_sta_cnx_times;
extern uint32_t s_sta_discnx_times;
extern uint8_t s_is_parent_set;
extern uint32_t s_mesh_beacon_interval;
extern uint8_t g_mesh_last_parent[116];
extern uint8_t g_mesh_last_parent_ie[58];
extern void *g_mesh_last_parent_chain;
extern uint8_t g_is_root_fixed;
extern uint8_t g_mesh_ext_vote_state[28];
extern uint8_t g_mesh_ie[58];
extern void *g_mesh_chain;
extern void *mesh_nwk_task;
extern void **g_osi_funcs_p;
extern void *mesh_timer_func;
extern uint8_t route_announce_timer[20];
extern uint8_t mie_monitor_timer[20];
extern uint8_t bcn_change_timer[20];
extern uint8_t root_connect_timer[20];
extern uint8_t candidate_monitor_timer[20];
extern uint8_t ps_control_timer[20];
extern uint16_t s_monitor_parent_config;
extern uint8_t s_parent_rssi_threshold[12];
extern uint32_t s_first_short_time_retries;
extern uint8_t g_mesh_ext_cfg[208];

extern uint32_t esp_mesh_conn_init(void *);
extern void esp_mesh_conn_deinit(void *);
extern uint32_t esp_mesh_create_mbox(void *, uint32_t, uint32_t);
extern void mesh_nwk_task_main(void *);
extern void mesh_nwk_task_deinit(void);
extern void mesh_timer_do_process(void);
extern void mesh_route_announce_timeout(void *);
extern void mesh_ie_monitor_timeout(void *);
extern void mesh_bcn_change_timeout(void *);
extern void mesh_root_connect_timeout(void *);
extern void mesh_candidate_monitor_timeout(void *);
extern void mesh_ps_control_timeout(void *);
extern void esp_mesh_set_parent_monitor_config(const void *);
extern void esp_mesh_get_rssi_threshold(void *);
extern void esp_wifi_vnd_mesh_get(void *, void *);
extern void esp_wifi_vnd_mesh_set(const void *, void *);
extern void mesh_process_parent_organized(void *);
extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);

/* Retain the calls to memset even for fixed-size local objects. */
extern void *nwk_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t alias_word __attribute__((__may_alias__));
typedef int32_t (*osi_task_create_fn)(void *, const char *, uint32_t,
                                      void *, uint32_t, void *);
typedef void (*osi_timer_setfn_fn)(void *, void *, void *);

static void nwk_init_timer(uint8_t timer[20], void (*callback)(void *))
{
    volatile alias_word *words = (volatile alias_word *)(void *)timer;

    for (size_t i = 0; i < 5; ++i)
        words[i] = 0;

    ((osi_timer_setfn_fn)g_osi_funcs_p[236 / 4])(
        timer, (void *)callback, NULL);
}

uint32_t esp_mesh_nwk_task_init(void)
{
    _Alignas(8) struct {
        uint32_t id;
        uint8_t payload[180];
    } event;
    _Alignas(4) uint8_t current_ie[58];

    if (esp_mesh_conn_init(g_mesh_conn) != 0) {
        esp_mesh_conn_deinit(g_mesh_conn);
        return UINT32_MAX;
    }

    if (*(const alias_word *)(const void *)mesh_nwk_mbox != 0)
        return 0;

    nwk_memset(event.payload, 0, sizeof event.payload);
    event.id = 48;
    nwk_memset(current_ie, 0, sizeof current_ie);

    s_mesh_rcandidate[6] = 0x88;
    s_rssi_backoff_times = 0;
    s_layer_backoff_times = 0;
    s_vote_ps_times = 0;
    s_vote_scan_times = 0;
    s_mesh_running_channel = 0;
    g_is_wifi_connecting = 0;
    g_is_wifi_disconnecting = 0;
    s_sta_cnx_times = 0;
    s_sta_discnx_times = 0;
    s_is_parent_set = 0;
    s_mesh_beacon_interval = 300;
    nwk_memset(g_mesh_last_parent, 0, sizeof g_mesh_last_parent);
    nwk_memset(g_mesh_last_parent_ie, 0, sizeof g_mesh_last_parent_ie);
    g_mesh_last_parent_chain = NULL;

    if (g_is_root_fixed == 0) {
        g_mesh_ext_vote_state[0] |= 0x04;
        g_mesh_ie[50] = 0;
    }

    mesh_nwk_mbox[8] &= 0xfe;
    if (esp_mesh_create_mbox(mesh_nwk_mbox, 96, 184) != 0)
        return 0x4007;

    if (mesh_nwk_task == NULL) {
        ((osi_task_create_fn)g_osi_funcs_p[148 / 4])(
            (void *)mesh_nwk_task_main, "MNWK", 0x1200, NULL, 15,
            &mesh_nwk_task);
        if (mesh_nwk_task == NULL) {
            mesh_nwk_task_deinit();
            return UINT32_MAX;
        }
    }

    mesh_timer_func = (void *)mesh_timer_do_process;
    nwk_init_timer(route_announce_timer, mesh_route_announce_timeout);
    nwk_init_timer(mie_monitor_timer, mesh_ie_monitor_timeout);
    nwk_init_timer(bcn_change_timer, mesh_bcn_change_timeout);
    nwk_init_timer(root_connect_timer, mesh_root_connect_timeout);
    nwk_init_timer(candidate_monitor_timer, mesh_candidate_monitor_timeout);
    nwk_init_timer(ps_control_timer, mesh_ps_control_timeout);

    esp_mesh_set_parent_monitor_config(&s_monitor_parent_config);
    esp_mesh_get_rssi_threshold(s_parent_rssi_threshold);
    s_first_short_time_retries = 0;
    esp_wifi_vnd_mesh_get(current_ie, NULL);

    uint8_t root_fixed = g_is_root_fixed;
    if (root_fixed != ((current_ie[30] >> 6) & 1u)) {
        if (root_fixed != 0)
            g_mesh_ie[30] |= 0x40;
        else
            g_mesh_ie[30] &= 0xbf;
        esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
    }

    uint8_t config = g_mesh_ext_cfg[4];
    if (config == 0)
        event.payload[0] = 2;
    if ((g_mesh_ext_cfg[196] & 2u) == 0)
        event.payload[0] |= 1;
    event.payload[1] = config;

    mesh_process_parent_organized(&event);
    if (event.id != 48)
        esp_mesh_push_to_nwk_queue(&event, 0);

    return 0;
}
