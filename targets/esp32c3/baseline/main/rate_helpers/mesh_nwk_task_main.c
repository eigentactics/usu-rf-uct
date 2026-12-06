/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t g_is_root_fixed, g_is_standalone_sta, g_is_wifi_connected;
extern uint8_t g_is_wifi_connecting, is_nwk_running;
extern uint8_t g_mesh_ie[58], g_mesh_ext_cfg[208], g_mesh_manual_nwk[8];
extern uint8_t g_mesh_current_parent[92], g_mesh_last_parent[116];
extern uint8_t g_mesh_last_parent_ie[58], g_mesh_cfg_switch_parent[20];
extern uint8_t g_mesh_self_map_addr[6], g_mesh_ext_vote_state[28];
extern uint8_t g_mesh_conn[712], g_mesh_rmv_opt[77], mesh_nwk_mbox[12];
extern uint8_t mesh_ps_control[80], ann_time_start[8];
extern uint8_t vote_log_time_start[8], vote_log_time_stop[8];
extern uint8_t s_parent_idle_list[8], s_parent_map_list[8], s_vote_invalid_list[8];
extern uint8_t s_mesh_rcandidate[10], s_mesh_root_addr[6];
extern uint8_t s_mesh_scan_req, s_mesh_scan_done, s_mesh_running_channel;
extern uint8_t s_mesh_rt_change_dbg, s_is_parent_set, s_parent_rssi_threshold[12];
extern uint16_t s_mesh_last_layer, g_mesh_max_layer;
extern uint32_t g_log_level, g_mesh_is_root, g_mesh_self_organized;
extern uint32_t g_mesh_topology, g_mesh_init_ps_type, g_mesh_passive_scan_time;
extern uint32_t g_mesh_stop_event_group, g_mesh_stop_reconnection;
extern uint32_t g_mesh_cfg_vote_percent, s_vote_scan_times, s_vote_rc_times;
extern uint32_t s_sta_cnx_times, s_sta_discnx_times, s_mesh_beacon_interval;
extern uint32_t mie_log_time_start;
extern void *g_mesh_nvs_settings, *g_mesh_chain, *g_mesh_last_parent_chain;
extern void *mesh_conn_mutex, *mesh_nwk_task, *mesh_timer_func;
extern void **g_osi_funcs_p;

extern void *retail_memset(void *, int, size_t) __asm__("memset");
extern void *retail_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int retail_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void mesh_nwk_delete_timers(void);
extern void esp_mesh_push_to_nwk_queue(void *, uint32_t);
extern void esp_mesh_push_to_ps_tx_queue(uint32_t);
extern void esp_wifi_vnd_mesh_set(void *, void *);
extern void esp_mesh_ie_update_capacity(void *, void *);
extern const char *nwk_event_id2str(uint32_t);
extern const char *discnx_reason_id2str(uint32_t);
extern const char *vote_start2str(uint32_t);
extern const char *vote_done2str(uint32_t);
extern const char *mesh_ie_type2str(uint32_t);
extern void mesh_nwk_process_child_event(uint32_t, void *);
extern void mesh_nwk_process_leaf(uint32_t, void *, void *);
extern void mesh_process_child_macconnected(void *, uint32_t);
extern void mesh_child_set_ps_duty(uint32_t, uint32_t, uint32_t);
extern void mesh_child_clr_ps_duty(uint32_t);
extern void esp_mesh_send_event_internal(uint32_t, void *, uint32_t);
extern void mesh_mutex_lock(void *, const char *, uint32_t);
extern void mesh_mutex_unlock(void *, const char *, uint32_t);
extern int esp_mesh_insert_child(uint32_t, void *);
extern void esp_mesh_remove_child(uint32_t, void *);
extern void esp_mesh_map_deauth(void *, uint32_t);
extern void mesh_nwk_process_yield_roots_monitor(void *, void *, void *, void *);
extern void mesh_nwk_process_yield_roots_announce(void *, void *, void *);
extern void esp_mesh_nvs_set_assoc(uint32_t);
extern void esp_mesh_nvs_set_layer(uint32_t);
extern int esp_mesh_send_rmv_announcement(uint32_t, void *, void *);
extern void esp_mesh_set_beacon_interval(uint32_t);
extern void mesh_bcn_change_timer_start(uint32_t);
extern int esp_wifi_scan_stop(void);
extern int esp_wifi_scan_start(void *, uint32_t);
extern int esp_wifi_disconnect(void);
extern int esp_wifi_get_mode(void *);
extern void esp_mesh_ap_list_clear(void *);
extern void mesh_nwk_process_scan_request(uint32_t, void *);
extern void mesh_nwk_process_scan_done(void *, void *);
extern void esp_mesh_flush_scan_result(void);
extern void esp_mesh_scan_done_vote(uint32_t, void *);
extern void esp_mesh_scan_done(void *, void *);
extern void mesh_nwk_process_look_for_network(void *, void *, void *, void *);
extern uint32_t esp_mesh_parent_select(void *, void *);
extern int mesh_nwk_check_no_parent_found(uint32_t, uint32_t, void *);
extern void mesh_nwk_process_no_parent(void *, void *);
extern void mesh_nwk_process_rootless(uint32_t);
extern void candidate_monitor_timer_start(uint32_t, uint32_t);
extern void esp_mesh_set_router_bssid(void *);
extern void mesh_set_root_candidate_ie(void *, int32_t, uint32_t, uint32_t);
extern void esp_mesh_process_ps_type(uint32_t, uint32_t);
extern void mesh_nwk_check_layer(uint32_t, void *, void *);
extern void mesh_ie_monitor_timeout_process(void);
extern void route_announce_timer_stop(void);
extern void route_announce_timeout_process(void);
extern void esp_mesh_clear_parent_candidate(void);
extern void esp_mesh_flush_upstream_packets(void);
extern void mesh_root_process_connect(void *, void *);
extern int esp_mesh_get_child_num(void);
extern void mesh_nwk_process_ie_change(void *, void *, void *);
extern void mesh_nwk_process_disconnected(void *);
extern int esp_mesh_is_my_ie_encrypted(void);
extern void mesh_nwk_process_reselect(uint32_t, uint32_t, void *);
extern void esp_mesh_sta_connect(const char *, uint32_t);
extern void mesh_node_process_disconnect(uint32_t, uint32_t, void *);
extern void mesh_root_process_disconnect(uint32_t, uint32_t, void *);
extern void mesh_nwk_process_conflict_discnx(uint32_t, void *, void *);
extern void mesh_node_process_cycle(uint32_t);
extern int mesh_vote_root_candidate(uint32_t);
extern void mesh_nwk_process_vote_done(void *, void *);
extern void esp_mesh_send_stop_vote(void);
extern void esp_mesh_lookup_route(void *, void *, void *);
extern void esp_mesh_delete_sub_children(int32_t, int32_t);
extern void esp_mesh_recv_release(uint32_t);
extern void esp_mesh_parent_reselect(uint32_t, uint32_t);
extern void mesh_connect_to_router(uint32_t);
extern void esp_mesh_nwk_redundant_route(void *);
extern int esp_mesh_refresh_routing_table(void *);
extern int esp_mesh_get_total_children_num(void);
extern void esp_mesh_monitor_nonassociated_children(void *, void *);
extern int mesh_is_better_parent(uint32_t, uint32_t, uint32_t, uint32_t);
extern int mesh_connect_to_candidate(void *);
extern int esp_mesh_get_ap_connections(void);
extern void esp_mesh_ie_update_rssi(void);
extern void clear_parent_clone(void) __asm__("esp_mesh_clear_parent.constprop.0.isra.0");
extern void mesh_node_process_healing(uint32_t, uint32_t, void *);
extern int mesh_nwk_check_conflict_roots(uint32_t, void *, void *);
extern int find_conflict_roots_clone(void *, void *) __asm__("mesh_nwk_find_conflict_roots.part.0");
extern void mesh_nwk_add_conflict_roots(void *, void *, void *);
extern void mesh_nwk_remove_conflict_roots(void *, void *);
extern int esp_mesh_is_roots_found(void);
extern void mesh_send_roots_stop(void *);
extern void mesh_send_roots_fixed(void *, uint32_t);
extern void mesh_nwk_manual_networking(void *);
extern int esp_mesh_remove_nonassociated_children(int32_t, void *, uint32_t);
extern void mesh_free(void *, const char *, uint32_t);
extern void mesh_nwk_io_process(void *);
extern void esp_mesh_io_sem_signal(void);
extern void mesh_adjust_passive_scan_time(uint32_t);

static uint16_t rd16(const void *p)
{
    const uint8_t *b = p;
    return (uint16_t)(b[0] | ((uint16_t)b[1] << 8));
}

static uint32_t rd32(const void *p)
{
    const uint8_t *b = p;
    return (uint32_t)b[0] | ((uint32_t)b[1] << 8) |
           ((uint32_t)b[2] << 16) | ((uint32_t)b[3] << 24);
}

static void wr16(void *p, uint16_t v)
{
    uint8_t *b = p;
    b[0] = (uint8_t)v;
    b[1] = (uint8_t)(v >> 8);
}

static void wr32(void *p, uint32_t v)
{
    uint8_t *b = p;
    b[0] = (uint8_t)v;
    b[1] = (uint8_t)(v >> 8);
    b[2] = (uint8_t)(v >> 16);
    b[3] = (uint8_t)(v >> 24);
}

static void wr64(void *p, uint64_t v)
{
    wr32(p, (uint32_t)v);
    wr32((uint8_t *)p + 4, (uint32_t)(v >> 32));
}

static int64_t rd64s(const uint8_t *b)
{
    return (int64_t)(int32_t)rd32(b + 4) * INT64_C(4294967296) + rd32(b);
}

static float load_float(const uint8_t *p)
{
    union { uint32_t bits; float value; } u;
    u.bits = rd32(p);
    return u.value;
}

typedef void (*log_fn)(unsigned, const char *, const char *, ...);
static const char tag[] = "mesh";
static const char source[] = "mesh_parent.c";
static const char task_name[] = "mesh_nwk_task_main";

static log_fn logger(void)
{
    return g_osi_funcs_p ? (log_fn)g_osi_funcs_p[83] : (log_fn)0;
}

static uint32_t log_time(void)
{
    return ((uint32_t (*)(void))g_osi_funcs_p[85])();
}

static uint64_t mesh_time(void)
{
    return ((uint64_t (*)(void))g_osi_funcs_p[66])();
}

static void signal_group(uint32_t group, uint32_t bits)
{
    if (group)
        ((uint32_t (*)(uint32_t, uint32_t))g_osi_funcs_p[33])(group, bits);
}

static void publish_ie(void)
{
    esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
}

static void update_capacity(void)
{
    esp_mesh_ie_update_capacity(g_mesh_ie, &g_mesh_chain);
}

static void reset_candidate(void)
{
    wr32(s_mesh_rcandidate + 4, 0);
    wr32(s_mesh_rcandidate, 0);
    wr16(s_mesh_rcandidate + 8, 0);
    s_mesh_rcandidate[6] = (uint8_t)-120;
}

static void clear_ie_vote_fields(void)
{
    g_mesh_ie[46] = 0;
    g_mesh_ie[47] = 0;
    g_mesh_ie[48] = 0;
    g_mesh_ie[49] = 0;
    g_mesh_ie[45] = 0;
}

static void clear_ie_child_fields(void)
{
    g_mesh_ie[20] = 0;
    g_mesh_ie[21] = 0;
    g_mesh_ie[24] = 0;
    g_mesh_ie[25] = 0;
}

static uint32_t current_layer(void)
{
    return g_mesh_topology ? rd16((const uint8_t *)&g_mesh_chain + 2)
                           : g_mesh_ie[15];
}

static uint32_t last_parent_layer(void)
{
    return g_mesh_topology ? rd16((const uint8_t *)&g_mesh_last_parent_chain + 2)
                           : g_mesh_last_parent_ie[15];
}

static void set_layer_fields(uint8_t *ie, void *chain, uint32_t layer)
{
    if (g_mesh_topology) {
        wr16(chain, (uint16_t)(g_mesh_max_layer - layer));
        wr16((uint8_t *)chain + 2, (uint16_t)layer);
    } else {
        ie[14] = (uint8_t)(g_mesh_max_layer - (uint8_t)layer);
        ie[15] = (uint8_t)layer;
    }
}

static int vote_limit_reached(void)
{
    int32_t limit = (int32_t)rd32(g_mesh_ext_vote_state + 12);
    return limit > 0 && (int32_t)s_vote_scan_times >= limit;
}

#define INFO_LOG if (g_log_level > 2 && (log = logger()) != 0)
#define LOG(fmt, ...) log(3, tag, fmt, ts, tag, __VA_ARGS__)
#define MAC(p) (p)[0], (p)[1], (p)[2], (p)[3], (p)[4], (p)[5]
#define B(off) (frame[(off)])
#define P(off) (frame + (off))
#define H(off) rd16(P(off))
#define W(off) rd32(P(off))
#define SH(off, val) wr16(P(off), (uint16_t)(val))
#define SW(off, val) wr32(P(off), (uint32_t)(val))
#define ROOT (*(uint8_t *)&g_mesh_is_root)
#define AUTO (*(uint8_t *)&g_mesh_self_organized)
#define VOTE (g_mesh_ext_vote_state[0])
#define CONNECTED (g_is_wifi_connected)
#define EVENT W(432)
#define NEXT W(616)
#define SET_NEXT(id) SW(616, id)
#define NOTICE(id, len) esp_mesh_send_event_internal(id, P(308), len)
#define LOCK(line) mesh_mutex_lock(mesh_conn_mutex, task_name, line)
#define UNLOCK(line) mesh_mutex_unlock(mesh_conn_mutex, task_name, line)

uint32_t mesh_nwk_task_main(void)
{
    _Alignas(16) uint8_t frame[812];
    uint32_t layer = rd16(&g_mesh_nvs_settings);
    uint32_t fixed, weak = 0, forced = 0, switched = 0;
    uint32_t scan_pending = 0, retry_hint = 0, root_hint = 0;
    uint32_t saved_interval = 0, old_reason = UINT32_MAX;
    log_fn log;
    uint32_t ts, result, id, n, flags, reason;
    const char *name, *detail;
    uint8_t *rec, *data;

    retail_memset(P(432), 0, 184);
    s_mesh_last_layer = (uint16_t)layer;
    SH(192, 0);
    retail_memset(P(360), 0, 71);
    B(208) = 4;
    fixed = g_is_root_fixed;
    SW(256, 48);
    SW(200, 0);
    B(209) = B(210) = B(211) = B(212) = B(213) = B(214) = 0;
    SW(248, 0);
    SW(252, 0);
    retail_memset(mesh_ps_control, 0, 80);
    is_nwk_running = 1;

    do {
        uint32_t queue = rd32(mesh_nwk_mbox);
        if (!queue)
            break;
        retail_memset(P(436), 0, 180);
        SW(432, 48);
        retail_memset(P(620), 0, 180);
        SET_NEXT(48);
        B(211) = B(212) = B(213) = B(214) = 0;
        retail_memset(P(304), 0, 56);

        if (((int (*)(uint32_t, void *, uint32_t))g_osi_funcs_p[29])
                (queue, P(432), UINT32_MAX) != 1)
            goto push_next;

        id = EVENT;
        if (id == 45) {
            is_nwk_running = 0;
            break;
        }

        switch (id) {
        case 1:
        case 2:
            CONNECTED = 0;
            if (g_mesh_ie[7]) {
                g_mesh_ie[7] = 0;
                publish_ie();
            }
            break;

        case 3:
            mesh_nwk_process_child_event(3, NULL);
            break;

        case 4:
            if (!g_mesh_ie[17])
                break;
            INFO_LOG {
                ts = log_time();
                name = nwk_event_id2str(EVENT);
                LOG("I (%d) %s: <%s>delete children, assoc:%d\n",
                    name, g_mesh_ie[17]);
            }
            mesh_nwk_process_leaf(105, P(208), P(616));
            g_mesh_ie[17] = 0;
            publish_ie();
            break;

        case 6:
            n = s_mesh_scan_req;
            if (n && !s_mesh_scan_done) {
                result = esp_wifi_scan_stop();
                if (result)
                    n = scan_pending;
                INFO_LOG {
                    ts = log_time();
                    name = nwk_event_id2str(EVENT);
                    detail = nwk_event_id2str(W(256));
                    LOG(result
                        ? "I (%d) %s: <%s>unexpected, unprocessed previous scan by %s\n"
                        : "I (%d) %s: <%s>unexpected, stop previous scan by %s\n",
                        name, detail);
                }
                scan_pending = n;
                SW(256, W(444));
                break;
            }
            if (!CONNECTED) {
                mesh_nwk_process_scan_request(W(444), P(616));
                if (NEXT != 48)
                    break;
            }
            if (s_mesh_scan_req || !s_mesh_scan_done)
                break;
            esp_mesh_ap_list_clear(s_parent_idle_list);
            esp_mesh_ap_list_clear(s_parent_map_list);
            retail_memset(P(260), 0, 44);
            if (W(444) == 43) {
                B(268) = B(437);
                SW(272, 1);
                if (B(438)) {
                    SW(260, (uintptr_t)(g_mesh_ext_cfg + 12));
                    B(250) = 1;
                    SW(272, 0);
                }
            } else {
                B(268) = s_mesh_running_channel;
                SW(272, B(436) ^ 1u);
            }
            B(269) = 1;
            n = W(440);
            if (!n)
                n = B(268) ? g_mesh_passive_scan_time : 300;
            SW(284, n);
            if (!esp_wifi_scan_start(P(260), 0)) {
                s_mesh_scan_req = 1;
                s_mesh_scan_done = 0;
                B(249) = B(268);
                SW(256, W(444));
            } else INFO_LOG {
                ts = log_time();
                name = nwk_event_id2str(EVENT);
                LOG("I (%d) %s: <%s>unexpected, fail to start scan\n", name);
            }
            break;

        case 7:
            if (scan_pending) {
                esp_mesh_flush_scan_result();
                INFO_LOG {
                    ts = log_time();
                    name = nwk_event_id2str(EVENT);
                    detail = nwk_event_id2str(W(256));
                    LOG("I (%d) %s: <%s>unexpected, flush scan results, request a new scan by %s\n",
                        name, detail);
                }
                SET_NEXT(6);
                SW(628, W(256));
                s_mesh_scan_req = 0;
                s_mesh_scan_done = 1;
                SW(256, 48);
                scan_pending = 0;
                break;
            }
            if (!s_mesh_scan_req || s_mesh_scan_done) {
                if (AUTO) {
                    esp_mesh_flush_scan_result();
                    INFO_LOG {
                        ts = log_time();
                        name = nwk_event_id2str(EVENT);
                        LOG("I (%d) %s: %d<%s>flush scan results, not triggered by mesh\n",
                            0xfb6, name);
                    }
                } else {
                    INFO_LOG {
                        ts = log_time();
                        LOG("I (%d) %s: %d<scan>self-organized is disabled, users shall read out scan results by themselves.\n",
                            0xfb9);
                    }
                    SW(304, 19);
                    B(308) = B(440);
                    NOTICE(19, 1);
                    scan_pending = 0;
                }
                break;
            }
            s_mesh_scan_done = 1;
            n = CONNECTED;
            s_mesh_scan_req = 0;
            B(223) = B(249);
            flags = W(256);
            if (!n && flags != 0 && flags != 48) {
                mesh_nwk_process_scan_done(P(248), P(616));
                SW(256, 48);
                B(249) = B(250) = 0;
                break;
            }
            SW(256, 48);
            weak = flags == 23;
            scan_pending = AUTO;
            if (!scan_pending) {
                esp_mesh_flush_scan_result();
                INFO_LOG {
                    ts = log_time();
                    name = nwk_event_id2str(EVENT);
                    LOG("I (%d) %s: %d<%s>self-organized is disabled, flush scan results.\n",
                        0xfdb, name);
                }
                break;
            }
            if (!n || flags == 23)
                scan_pending = ROOT;
            if (scan_pending) {
                if (!(VOTE & 4) && (rd32(g_mesh_ext_vote_state) & 3) == 1) {
                    ++s_vote_scan_times;
                    SET_NEXT(32);
                    esp_mesh_scan_done_vote(B(249), P(620));
                    scan_pending = 0;
                } else {
                    n = VOTE & 4;
                    esp_mesh_flush_scan_result();
                    scan_pending = 0;
                    INFO_LOG {
                        ts = log_time();
                        name = nwk_event_id2str(EVENT);
                        LOG(n ? "I (%d) %s: %d<%s>%s flush scan results%s%s%s\n"
                              : "I (%d) %s: %d<%s>%s wtf, flush scan results%s%s%s\n",
                            n ? 0xfe4 : 0xff4, name, ROOT ? "root" : "non-root",
                            VOTE & 1 ? ", vote started" : "",
                            VOTE & 4 ? ", vote stopped" : "",
                            VOTE & 2 ? ", from scan" : "");
                    }
                }
                break;
            }
            if (s_is_parent_set && flags != 23)
                break;
            B(220) = (uint8_t)root_hint;
            SH(216, layer);
            B(221) = (uint8_t)weak;
            B(219) = (uint8_t)fixed;
            SH(192, 0);
            esp_mesh_scan_done(P(216), P(192));
            n = B(192);
            B(624) = (uint8_t)weak;
            retry_hint = n ^ 1u;
            SET_NEXT(8);
            SW(620, n);
            if (layer == 1)
                layer = n + 1;
            break;

        case 8:
            n = CONNECTED;
            if (B(440) && !n)
                break;
            SH(216, layer);
            B(218) = W(436) != 0;
            if (n != weak) {
                INFO_LOG {
                    ts = log_time();
                    name = nwk_event_id2str(EVENT);
                    LOG("I (%d) %s: <%s>scan done weak:%d, is_weak_parent:%d, g_is_wifi_connected:%d\n",
                        name, B(440), weak, CONNECTED);
                    n = CONNECTED;
                }
                if (n != weak && (log = logger()) != 0) {
                    ts = log_time();
                    log(1, tag, "E (%d) %s: [%s,%d] pandora\n\n", ts, tag, source, 0x1033);
                }
            }
            B(219) = (uint8_t)fixed;
            B(221) = (uint8_t)weak;
            B(222) = (uint8_t)retry_hint;
            result = esp_mesh_parent_select(P(216), P(192));
            if (result == 0 || result == 0x4033 || result == 0x4034) {
                SW(200, 0);
                if (result == 0x4033)
                    candidate_monitor_timer_start(8, 0);
                break;
            }
            n = W(200) + 1;
            SW(200, n);
            if (mesh_nwk_check_no_parent_found(EVENT, n, P(304)) &&
                (!root_hint || (int32_t)W(200) <= 31)) {
                if (result == 0x400e) {
                    SET_NEXT(6);
                    if ((int32_t)W(200) % 3 == 0)
                        B(620) = 1;
                }
            } else {
                SW(200, 0);
                if (g_is_root_fixed && layer == 2) {
                    if (result == 0x400e) {
                        SET_NEXT(6);
                        B(620) = 1;
                        s_mesh_running_channel = 0;
                    }
                } else {
                    mesh_nwk_process_no_parent(P(208), P(616));
                    mesh_nwk_process_rootless(1);
                    s_mesh_last_layer = 0;
                    layer = 0;
                }
            }
            break;

        case 9:
            if (!s_is_parent_set) {
                result = esp_wifi_disconnect();
                INFO_LOG {
                    ts = log_time();
                    name = nwk_event_id2str(EVENT);
                    if (result)
                        LOG("I (%d) %s: <%s>should not happen, err:0x%x\n", name, result);
                    else
                        LOG("I (%d) %s: <%s>initiate disconnection, force parent re-select\n", name);
                }
                break;
            }
            if (ROOT && !(g_mesh_ext_cfg[196] & 2))
                esp_mesh_set_router_bssid(P(469));
            CONNECTED = 1;
            n = B(475);
            g_is_wifi_connecting = 0;
            s_mesh_running_channel = (uint8_t)n;
            retail_memcpy(g_mesh_current_parent, P(469), 6);
            layer = AUTO ? current_layer() : rd16(g_mesh_manual_nwk + 4);
            set_layer_fields(g_mesh_ie, &g_mesh_chain, layer);
            if (layer == 2)
                mesh_set_root_candidate_ie(g_mesh_current_parent, (int8_t)g_mesh_current_parent[44], 0, 0);
            reset_candidate();
            n = layer >= g_mesh_max_layer ? 3 : layer == 1 ? 1 : 2;
            g_mesh_ie[7] = (uint8_t)n;
            esp_mesh_process_ps_type(n, g_mesh_init_ps_type);
            esp_mesh_set_beacon_interval(300);
            n = g_is_root_fixed;
            clear_ie_vote_fields();
            if (!n) {
                g_mesh_ie[50] = 0;
                VOTE = (VOTE & ~7u) | 4u;
                g_mesh_ie[30] &= (uint8_t)~2u;
            }
            g_mesh_ie[30] |= 4;
            publish_ie();
            mesh_nwk_check_layer(layer, P(208), P(616));
            mie_log_time_start = (uint32_t)mesh_time();
            mesh_ie_monitor_timeout_process();
            if (ROOT) {
                route_announce_timer_stop();
            } else {
                SET_NEXT(17);
                if (switched)
                    switched = weak;
                candidate_monitor_timer_start(9, switched);
            }
            esp_mesh_clear_parent_candidate();
            s_mesh_last_layer = (uint16_t)layer;
            esp_mesh_nvs_set_layer(layer);
            esp_mesh_nvs_set_assoc(g_mesh_ie[17]);
            if (!AUTO && !retail_memcmp(g_mesh_current_parent, MESH_ZERO_ADDR, 6))
                retail_memcpy(g_mesh_current_parent, P(469), 6);
            SW(304, 7);
            retail_memcpy(P(308), P(436), 52);
            B(358) = mesh_ps_control[24];
            SH(356, layer);
            NOTICE(7, 52);
            SW(304, 11);
            SW(308, g_mesh_ie[57]);
            NOTICE(11, 4);
            if (layer == 2)
                mesh_nwk_process_rootless(0);
            if (layer > 1) {
                weak = g_is_root_fixed;
                if (!weak) {
                    switched = retry_hint = root_hint = 0;
                    break;
                }
            }
            if (ROOT) {
                esp_mesh_flush_upstream_packets();
                mesh_root_process_connect(P(304), P(436));
            }
            SW(304, 14);
            if (ROOT) {
                retail_memcpy(P(308), g_mesh_self_map_addr, 6);
                retail_memcpy(s_mesh_root_addr, g_mesh_self_map_addr, 6);
            } else if (g_is_root_fixed && retail_memcmp(g_mesh_ie + 31, MESH_ZERO_ADDR, 6)) {
                retail_memcpy(P(308), g_mesh_ie + 31, 6);
                retail_memcpy(s_mesh_root_addr, g_mesh_ie + 31, 6);
            }
            NOTICE(14, 6);
            switched = retry_hint = root_hint = weak = 0;
            break;

        case 10:
            esp_mesh_push_to_ps_tx_queue(12);
            esp_mesh_push_to_ps_tx_queue(13);
            flags = B(436);
            n = CONNECTED;
            if ((n && (flags & 1)) || (!n && (flags & 2))) {
                INFO_LOG {
                    ts = log_time();
                    name = nwk_event_id2str(EVENT);
                    LOG(n ? "I (%d) %s: <%s>already connected, ignore it\n"
                          : "I (%d) %s: <%s>already disconnected, ignore it\n", name);
                }
                break;
            }
            if (!n && (flags & 1) && g_mesh_stop_reconnection != 1) {
                INFO_LOG {
                    ts = log_time();
                    name = nwk_event_id2str(EVENT);
                    LOG("I (%d) %s: <%s>already reconnecting, ignore it, stop_reconnection:%d\n",
                        name, g_mesh_stop_reconnection);
                }
                break;
            }
            weak = 0;
            if (switched && B(476) == 8) {
                esp_mesh_clear_parent_candidate();
                weak = switched;
            }
            SW(304, 8);
            retail_memcpy(P(308), P(437), 41);
            mesh_nwk_process_disconnected(P(304));
            if (!forced)
                old_reason = B(476);
            INFO_LOG {
                ts = log_time();
                reason = B(476);
                detail = discnx_reason_id2str(reason);
                n = s_sta_discnx_times;
                name = ROOT ? "root" : "non-root";
                flags = VOTE;
                LOG("I (%d) %s: [wifi]disconnected reason:%d(%s), continuous:%d/max:%d, %s, vote(%s,%s)<%s><%s>\n",
                    reason, detail, n, 12, name, flags & 1 ? "started" : "",
                    flags & 4 ? "stopped" : "",
                    B(476) == 107 && esp_mesh_is_my_ie_encrypted() ? "my IE encrypted" : "",
                    weak ? "weak" : "");
            }
            if (!ROOT) {
                if (layer == 2)
                    esp_mesh_set_beacon_interval(300);
                route_announce_timer_stop();
                g_mesh_ie[7] = 0;
                g_mesh_ie[29] = (uint8_t)-120;
                mesh_set_root_candidate_ie(NULL, 0, 0, 0);
                n = g_is_root_fixed;
                clear_ie_child_fields();
                if (!n) {
                    reset_candidate();
                    mesh_set_root_candidate_ie(NULL, 0, 0, 0);
                    mesh_set_root_candidate_ie(NULL, 0, 0, 1);
                    clear_ie_vote_fields();
                }
                publish_ie();
            }
            if (!esp_wifi_disconnect()) {
                if (!(W(436) & 3))
                    forced = 1;
                break;
            }
            if (B(476) != old_reason) INFO_LOG {
                ts = log_time();
                reason = B(476);
                name = discnx_reason_id2str(reason);
                detail = discnx_reason_id2str(old_reason);
                LOG("I (%d) %s: [wifi]disconnected reason, new:%d(%s), old:%d(%s)%s\n",
                    reason, name, old_reason, detail, forced ? ", force" : "");
            }
            B(476) = (uint8_t)old_reason;
            flags = B(436) & 252;
            if (flags == 12) {
                mesh_node_process_disconnect((uint8_t)old_reason, layer, P(616));
                if (layer == 2)
                    mesh_nwk_process_rootless(1);
                switched = forced = weak = 0;
                break;
            }
            if (flags) {
                mesh_nwk_process_reselect((W(436) >> 2) & 63, (uint8_t)old_reason, P(616));
                forced = 0;
                if (NEXT != 48)
                    break;
            }
            reason = B(476);
            if (layer == 2 && (reason == 101 || reason == 105)) {
                esp_mesh_sta_connect(task_name, 0x11da);
                forced = 0;
            } else if (reason == 108) {
                if (!g_is_root_fixed) {
                    g_mesh_ie[50] = 0;
                    VOTE |= 4;
                }
                SET_NEXT(34);
                SW(620, 1);
                forced = 0;
            } else if (!AUTO || reason == 2 || reason == 4 || reason == 200) {
                esp_mesh_sta_connect(task_name, 0x11f5);
                forced = 0;
            } else if (ROOT) {
                mesh_root_process_disconnect(reason, layer, P(616));
                forced = 0;
            } else {
                forced = 0;
                n = (uint8_t)(reason - 100);
                if (reason == 5 || (n <= 9 && ((703u >> n) & 1))) {
                    if (reason == 104) {
                        s_mesh_running_channel = 0;
                        switched = 0;
                        /* Retail +0x1988/+0x198a: a2 = sp+616, a1 = sp+208 (the 7-byte record). */
                        mesh_nwk_process_conflict_discnx(EVENT, P(208), P(616));
                    } else {
                        if (reason == 100)
                            mesh_node_process_cycle(10);
                        mesh_node_process_disconnect(B(476), layer, P(616));
                    }
                    switched = weak = 0;
                } else if (s_is_parent_set) {
                    esp_mesh_sta_connect(task_name, 0x1234);
                } else {
                    esp_wifi_get_mode(P(204));
                    if (g_is_standalone_sta || W(204) != 1)
                        SET_NEXT(6);
                }
            }
            break;

        case 12:
            INFO_LOG {
                ts = log_time();
                name = nwk_event_id2str(EVENT);
                LOG("I (%d) %s: <%s>the parent connecting to is no longer a MAP\n", name);
            }
            esp_mesh_parent_reselect(EVENT, 2);
            break;

        case 13:
            n = B(443);
            if (n) {
                mesh_ps_control[33] = 1;
                result = 26;
                if (!B(442)) {
                    mesh_ps_control[27] = 1;
                    mesh_ps_control[24] = (uint8_t)n;
                    mesh_ps_control[25] = B(444);
                    result = 24;
                }
                SW(304, result);
                B(308) = (uint8_t)n;
                NOTICE(result, 9);
            } else if (CONNECTED) {
                g_mesh_last_parent[44] = B(438);
                set_layer_fields(g_mesh_last_parent_ie, &g_mesh_last_parent_chain, H(436));
                g_mesh_last_parent_ie[17] = B(439);
                INFO_LOG {
                    ts = log_time();
                    LOG("I (%d) %s: %d<assoc>parent layer:%d, channel:%d, rssi:%d, assoc:%d, rssi threshold<%d,%d,%d>\n",
                        0x1407, H(436), s_mesh_running_channel, (int8_t)B(438), B(439),
                        (int32_t)rd32(s_parent_rssi_threshold),
                        (int32_t)rd32(s_parent_rssi_threshold + 4),
                        (int32_t)rd32(s_parent_rssi_threshold + 8));
                }
            }
            break;

        case 14:
            if (!CONNECTED)
                break;
            n = B(441);
            if (n) {
                if (mesh_is_better_parent(H(436), B(439), last_parent_layer(), g_mesh_last_parent_ie[17]) ||
                    (int32_t)rd32(g_mesh_cfg_switch_parent + 12) >= (int8_t)g_mesh_last_parent[44]) {
                    if (mesh_connect_to_candidate(P(436)))
                        SET_NEXT(6);
                    else
                        switched = n;
                    break;
                }
                INFO_LOG {
                    ts = log_time();
                    uint8_t candidate[6], parent[6];
                    for (unsigned i = 0; i < 6; ++i) {
                        candidate[i] = B(445 + i);
                        parent[i] = g_mesh_last_parent[i];
                    }
                    uint32_t cl = H(436), ca = B(439);
                    int cr = (int8_t)B(438), pr = (int8_t)g_mesh_last_parent[44];
                    uint32_t pl = last_parent_layer(), pa = g_mesh_last_parent_ie[17];
                    int connections = esp_mesh_get_ap_connections();
                    LOG("I (%d) %s: %d[switch]clear candidate:%02x:%02x:%02x:%02x:%02x:%02x<layer:%d, rssi:%d, assoc:%d>, parent:%02x:%02x:%02x:%02x:%02x:%02x<layer:%d, rssi:%d, assoc:%d>max cnx:%d\n",
                        0x13cb, MAC(candidate), cl, cr, ca, MAC(parent), pl, pr, pa, connections);
                }
            }
            candidate_monitor_timer_start(14, 0);
            break;

        case 15:
            if (B(436)) {
                if (!B(437))
                    mesh_process_child_macconnected(P(432), layer);
                n = B(438);
                mesh_child_set_ps_duty((uint8_t)(B(446) - 1), B(439), n);
                SW(304, 25);
                B(308) = (uint8_t)n;
                retail_memcpy(P(309), P(440), 8);
                NOTICE(25, 9);
            } else {
                LOCK(0xefd);
                result = esp_mesh_insert_child((uint8_t)(B(446) - 1), P(440));
                UNLOCK(0xeff);
                if (result) {
                    if ((log = logger()) != 0) {
                        ts = log_time();
                        log(1, tag, "E (%d) %s: [%s,%d] insert child error, aid:%d, %02x:%02x:%02x:%02x:%02x:%02x\n",
                            ts, tag, source, 0xf01, B(446), MAC(P(440)));
                    }
                    esp_mesh_map_deauth(P(440), 0);
                } else {
                    mesh_nwk_process_child_event(15, NULL);
                    mesh_nwk_process_yield_roots_monitor(P(360), P(440), NULL, P(616));
                    update_capacity();
                    esp_mesh_nvs_set_assoc(g_mesh_ie[17]);
                    SW(304, 3);
                    SW(308, W(440));
                    SW(312, W(444));
                    NOTICE(3, 8);
                }
            }
            break;

        case 16:
            data = ROOT ? NULL : P(208);
            LOCK(0xf1e);
            esp_mesh_remove_child((uint8_t)(B(442) - 1), data);
            UNLOCK(0xf20);
            n = (uint8_t)(B(442) - 1);
            mesh_child_clr_ps_duty(n);
            if (data && (B(211) || (W(212) & 0xffffffu)))
                esp_mesh_send_rmv_announcement(n, data, P(616));
            mesh_nwk_process_child_event(16, NULL);
            SW(304, 4);
            retail_memcpy(P(308), P(436), 10);
            NOTICE(4, 10);
            update_capacity();
            esp_mesh_nvs_set_assoc(g_mesh_ie[17]);
            esp_mesh_set_beacon_interval(g_mesh_init_ps_type ? 300 : 100);
            mesh_bcn_change_timer_start(300);
            break;

        case 17:
            if (CONNECTED) {
                wr64(ann_time_start, mesh_time());
                n = g_mesh_topology ? 0 : esp_mesh_get_child_num();
                if (ROOT || n)
                    route_announce_timer_stop();
                else
                    route_announce_timeout_process();
            }
            break;

        case 18:
            if (retail_memcmp(P(436), MESH_ZERO_ADDR, 6)) {
                if (retail_memcmp(P(442), MESH_ZERO_ADDR, 6)) {
                    esp_mesh_monitor_nonassociated_children(P(436), P(442));
                    if (s_mesh_rt_change_dbg) {
                        int total = esp_mesh_get_total_children_num();
                        if (total != (int)rd16(g_mesh_ie + 22) - 1) INFO_LOG {
                            ts = log_time();
                            LOG("I (%d) %s: %d<route-m>new:%d, current:%d, child:%02x:%02x:%02x:%02x:%02x:%02x, sub-child:%02x:%02x:%02x:%02x:%02x:%02x\n",
                                0x139c, total, rd16(g_mesh_ie + 22), MAC(P(436)), MAC(P(442)));
                        }
                    }
                }
                update_capacity();
            }
            mesh_nwk_process_yield_roots_monitor(P(360), P(436), P(442), P(616));
            break;

        case 19:
            if (B(436)) {
                LOCK(0x1336);
                esp_mesh_nwk_redundant_route(P(432));
                UNLOCK(0x1338);
            } else {
                LOCK(0x133b);
                result = esp_mesh_refresh_routing_table(P(438));
                UNLOCK(0x133d);
                if (result == 0x4032) {
                    if (s_mesh_rt_change_dbg && W(438) == 3) {
                        if (g_mesh_topology) {
                            n = H(458);
                            data = P(460);
                        } else {
                            n = B(458);
                            data = P(459);
                        }
                        int total = esp_mesh_get_total_children_num();
                        if (total != (int)rd16(g_mesh_ie + 22) - 1) INFO_LOG {
                            ts = log_time();
                            LOG("I (%d) %s: %d<route-a>new:%d, current:%d, depth:%d, child:%02x:%02x:%02x:%02x:%02x:%02x, sub-child:%02x:%02x:%02x:%02x:%02x:%02x\n",
                                0x134d, total, rd16(g_mesh_ie + 22), n, MAC(P(452)), MAC(data));
                        }
                    }
                    update_capacity();
                }
                if (W(438) == 3)
                    mesh_nwk_process_yield_roots_announce(P(360), P(438), P(616));
            }
            break;

        case 20:
            INFO_LOG {
                ts = log_time();
                name = nwk_event_id2str(EVENT);
                flags = W(436);
                LOG("I (%d) %s: <%s><%s><%s><%s><%s><%s><%s><%s>\n",
                    name, flags & 1 ? "LAYER" : "", flags & 2 ? "TODS" : "",
                    flags & 4 ? "START VOTE" : "", flags & 8 ? "ROOT ADDR" : "",
                    flags & 16 ? "ROOT LOST" : "", flags & 32 ? "ROOT-FIXED" : "",
                    !(flags & 64) ? "" : B(445) & 32 ? "ROOTS FOUND" : "ROOTS FIXED");
            }
            if (CONNECTED) {
                if (W(436) & 9)
                    layer = H(440);
            } else if (!B(455)) {
                break;
            }
            if (W(436) & 32) {
                fixed = (B(445) >> 6) & 1;
                g_is_root_fixed = (uint8_t)fixed;
            }
            mesh_nwk_process_ie_change(P(436), P(208), P(616));
            break;

        case 21: {
            void (*timer)(uint32_t) = (void (*)(uint32_t))mesh_timer_func;
            if (timer && W(436))
                timer(W(436));
            if (B(440) == 3 && CONNECTED) {
                layer = current_layer();
                s_mesh_last_layer = (uint16_t)layer;
            }
            break;
        }

        case 22:
            INFO_LOG {
                ts = log_time();
                LOG("I (%d) %s: %d[cycle]looking for a new parent, [L:%d]\n",
                    0x124c, s_mesh_last_layer);
            }
            mesh_node_process_cycle(22);
            break;

        case 23:
            if (!CONNECTED)
                break;
            n = H(436);
            if (n) {
                g_mesh_last_parent[44] = B(438);
                set_layer_fields(g_mesh_last_parent_ie, &g_mesh_last_parent_chain, n);
                g_mesh_last_parent_ie[17] = B(439);
            } else {
                esp_mesh_ie_update_rssi();
                g_mesh_last_parent[44] = g_mesh_ie[28];
            }
            INFO_LOG {
                ts = log_time();
                name = H(436) ? "passive" : "active";
                n = last_parent_layer();
                detail = mesh_ie_type2str(g_mesh_ie[7]);
                LOG("I (%d) %s: %d<%s>parent layer:%d(%s), channel:%d, rssi:%d, assoc:%d(cnx rssi threshold:%d)my_assoc:%d\n",
                    0x1429, name, n, detail, s_mesh_running_channel, (int8_t)g_mesh_last_parent[44],
                    g_mesh_last_parent_ie[17], (int32_t)rd32(g_mesh_cfg_switch_parent + 4), g_mesh_ie[17]);
            }
            if (H(436) && B(440) && g_mesh_ie[17]) {
                INFO_LOG {
                    ts = log_time();
                    LOG("I (%d) %s: %d[worse]delete children(assoc:%d), parent layer:%d, worse:%d, rssi:%d, threshold.low:%d\n",
                        0x143b, g_mesh_ie[17], H(436), B(440), (int8_t)B(438),
                        (int32_t)rd32(s_parent_rssi_threshold + 8));
                }
                mesh_nwk_process_leaf(109, P(208), P(616));
                g_mesh_ie[17] = 0;
                publish_ie();
            }
            SW(624, 1500);
            SET_NEXT(6);
            SW(628, 23);
            break;

        case 24:
            SW(304, 8);
            retail_memcpy(P(308), P(437), 41);
            mesh_nwk_process_disconnected(P(304));
            result = esp_wifi_disconnect();
            clear_parent_clone();
            if (layer)
                retry_hint = s_sta_cnx_times != 0;
            B(204) = 0;
            mesh_node_process_healing(B(476), layer, P(204));
            INFO_LOG {
                ts = log_time();
                LOG("I (%d) %s: %d[%s]looking for a new parent, [L:%d]try layer:%d%s%s\n",
                    0x145b, retry_hint ? "healing" : "disconnect", layer, s_mesh_last_layer,
                    B(204) ? "[revote]" : "", result ? "[scan]" : "");
            }
            weak = 0;
            if (result)
                SET_NEXT(6);
            break;

        case 25:
            mesh_nwk_process_leaf(102, P(208), P(616));
            g_mesh_ie[17] = 0;
            publish_ie();
            break;

        case 26:
            result = esp_mesh_is_roots_found();
            if (B(438) == 1) {
                INFO_LOG {
                    ts = log_time();
                    name = nwk_event_id2str(EVENT);
                    detail = mesh_ie_type2str(g_mesh_ie[7]);
                    LOG("I (%d) %s: <%s>%s, layer:%d, root_addr:%02x:%02x:%02x:%02x:%02x:%02x, conflict_roots.num:%d<%s>\n",
                        name, detail, H(436), MAC(P(439)), B(360), result ? "conflict" : "");
                }
                retail_memcpy(s_mesh_root_addr, P(439), 6);
                if (H(436) > 1) {
                    SW(304, 14);
                    retail_memcpy(P(308), P(439), 6);
                    retail_memcpy(g_mesh_ie + 31, P(439), 6);
                    NOTICE(14, 6);
                }
            } else {
                INFO_LOG {
                    ts = log_time();
                    name = nwk_event_id2str(EVENT);
                    detail = mesh_ie_type2str(g_mesh_ie[7]);
                    LOG("I (%d) %s: <%s>%s, layer:%d, child:%02x:%02x:%02x:%02x:%02x:%02x, conflict_roots.num:%d<%s>\n",
                        name, detail, current_layer(), MAC(P(439)), B(360), result ? "conflict" : "");
                }
                mesh_send_roots_fixed(P(439), B(360));
                mesh_nwk_remove_conflict_roots(P(439), P(360));
            }
            if (result)
                mesh_send_roots_stop(P(439));
            break;

        case 27:
        case 28:
            if (!ROOT)
                break;
            esp_mesh_ie_update_rssi();
            retail_memcpy(P(224), P(436), 12);
            if (mesh_nwk_check_conflict_roots(28, P(224), P(360)) != 0x4035) {
                retail_memcpy(P(240), g_mesh_ie + 31, 6);
                B(246) = g_mesh_ie[37];
                SH(238, rd16(g_mesh_ie + 20));
                mesh_nwk_add_conflict_roots(P(236), P(224), P(360));
            }
            break;

        case 29: {
            if (!ROOT)
                break;
            retail_memcpy(P(224), P(436), 12);
            if (mesh_nwk_check_conflict_roots(29, P(224), P(360)) == 0x4035)
                break;
            int index = find_conflict_roots_clone(P(228), P(360));
            if (index != -1 && (B(361 + 7 * index) & 2)) {
                retail_memcpy(P(240), g_mesh_ie + 31, 6);
                B(246) = g_mesh_ie[37];
                SH(238, rd16(g_mesh_ie + 20));
            }
            g_mesh_ie[29] = (uint8_t)-120;
            g_mesh_ie[7] = 0;
            mesh_set_root_candidate_ie(NULL, 0, 0, 0);
            clear_ie_child_fields();
            publish_ie();
            s_mesh_last_layer = 0;
            s_mesh_running_channel = 0;
            mesh_nwk_process_conflict_discnx(EVENT, 0, P(616));
            ROOT = 0;
            esp_mesh_recv_release(1);
            SW(304, 17);
            B(308) = B(234);
            SH(310, H(226));
            SW(312, W(228));
            SH(316, H(232));
            layer = 0;
            NOTICE(17, 10);
            break;
        }

        case 30:
            retail_memcpy(P(224), P(436), 12);
            mesh_nwk_check_conflict_roots(30, P(224), P(360));
            break;

        case 31:
            if (!CONNECTED)
                break;
            if (rd32(g_mesh_ext_vote_state + 20) == 2 && ((VOTE & 1) || ROOT)) {
                INFO_LOG {
                    ts = log_time();
                    name = nwk_event_id2str(EVENT);
                    detail = vote_start2str(W(456));
                    LOG("I (%d) %s: <%s>asked by %s, ignore, %s(%s)\n",
                        name, detail, VOTE & 1 ? "vote is started" : "", ROOT ? "root" : "");
                }
                break;
            }
            reset_candidate();
            s_vote_rc_times = 0;
            s_vote_scan_times = 0;
            retail_memcpy(g_mesh_ext_vote_state + 4, P(436), 24);
            if (!g_is_root_fixed) {
                g_mesh_ie[50] = (uint8_t)W(452);
                VOTE = (VOTE & ~7u) | 1u;
            }
            g_mesh_ie[30] |= 2;
            mesh_set_root_candidate_ie(NULL, 0, 0, 1);
            if (rd32(g_mesh_ext_vote_state + 20) == 2)
                mesh_set_root_candidate_ie(NULL, 0, 0, 0);
            publish_ie();
            {
                uint64_t start = mesh_time();
                g_mesh_cfg_vote_percent = W(436);
                wr64(vote_log_time_start, start);
            }
            INFO_LOG {
                ts = log_time();
                name = nwk_event_id2str(EVENT);
                double percent = (double)load_float(P(436));
                n = W(452);
                LOG("I (%d) %s: <%s>percentage threshold:%f, attempts:%d, reason:%d%s[time:%lldms]\n",
                    name, percent, W(444), n, n == 2 ? "<by children>" : "<by root>",
                    (long long)(rd64s(vote_log_time_start) >> 10));
            }
            SW(304, 12);
            SW(308, W(452));
            SW(312, W(444));
            if (B(440)) {
                SW(316, W(444));
                SH(320, H(448));
            } else {
                SW(316, 0);
                SH(320, 0);
            }
            NOTICE(12, 16);
            esp_mesh_ap_list_clear(s_vote_invalid_list);
            SET_NEXT(6);
            SW(628, 31);
            saved_interval = s_mesh_beacon_interval;
            esp_mesh_set_beacon_interval(g_mesh_init_ps_type ? 300 : 100);
            break;

        case 32:
            n = W(436);
            if (VOTE & 4) {
                if (n == 5) {
                    SET_NEXT(33);
                    SW(624, W(440));
                    SW(628, W(444));
                }
                break;
            }
            if (!n) {
                result = mesh_vote_root_candidate(rd32(g_mesh_ext_vote_state + 20));
            } else {
                result = UINT32_MAX;
                if (!g_is_root_fixed) {
                    VOTE |= 4;
                    g_mesh_ie[50] = 0;
                }
            }
            if (vote_limit_reached() || (VOTE & 4)) {
                INFO_LOG {
                    ts = log_time();
                    name = nwk_event_id2str(EVENT);
                    if (!result) {
                        LOG("I (%d) %s: <%s>new voted root, s_vote_scan_times:%d\n",
                            name, s_vote_scan_times);
                    } else {
                        detail = vote_limit_reached() ? "reach max times" : vote_done2str(W(436));
                        LOG("I (%d) %s: <%s>reason:%s, s_vote_scan_times:%d\n",
                            name, detail, s_vote_scan_times);
                    }
                }
                if (vote_limit_reached())
                    wr64(vote_log_time_stop, mesh_time());
                if (!(VOTE & 2))
                    esp_mesh_send_event_internal(13, NULL, 0);
                esp_mesh_ap_list_clear(s_vote_invalid_list);
                esp_mesh_set_beacon_interval(saved_interval);
                mesh_nwk_process_vote_done(P(432), P(616));
                saved_interval = 0;
            } else if (CONNECTED) {
                SET_NEXT(6);
                SW(628, 32);
            } else {
                SET_NEXT(32);
                SW(620, 6);
            }
            break;

        case 33:
            n = ROOT;
            if (!n)
                break;
            esp_mesh_send_stop_vote();
            ROOT = 0;
            set_layer_fields(g_mesh_ie, &g_mesh_chain, 0);
            g_mesh_ie[22] = 1;
            g_mesh_ie[30] &= (uint8_t)~2u;
            g_mesh_ie[20] = g_mesh_ie[21] = 0;
            g_mesh_ie[23] = g_mesh_ie[24] = g_mesh_ie[25] = 0;
            g_mesh_ie[7] = 0;
            publish_ie();
            INFO_LOG {
                ts = log_time();
                name = nwk_event_id2str(EVENT);
                LOG("I (%d) %s: <%s>new root:%02x:%02x:%02x:%02x:%02x:%02x, reason:%d\n",
                    name, MAC(P(442)), B(441));
            }
            LOCK(0x12f3);
            esp_mesh_lookup_route(P(442), P(191), P(196));
            INFO_LOG {
                ts = log_time();
                LOG("I (%d) %s: [waive]new root:%02x:%02x:%02x:%02x:%02x:%02x, cidx:%d, sub_cidx:%d[%d]\n",
                    MAC(P(442)), (int8_t)B(191), (int8_t)B(196), (int16_t)H(198));
            }
            if (B(191) != 255)
                esp_mesh_remove_child(B(191), NULL);
            else if (H(198) != UINT16_MAX)
                esp_mesh_delete_sub_children((int8_t)B(196), (int8_t)B(198));
            UNLOCK(0x12fe);
            if (B(191) != 255)
                esp_mesh_map_deauth(P(442), 108);
            esp_mesh_recv_release(1);
            INFO_LOG {
                ts = log_time();
                LOG("I (%d) %s: [waive]looking for a new parent, [L:%d]try layer:%d\n", layer, 2);
            }
            esp_mesh_parent_reselect(EVENT, 2);
            SW(304, 15);
            SW(308, B(441));
            retail_memcpy(P(312), P(442), 6);
            NOTICE(15, 12);
            root_hint = n;
            break;

        case 34:
            INFO_LOG {
                ts = log_time();
                name = nwk_event_id2str(EVENT);
                LOG("I (%d) %s: <%s>triggered by %s\n", name,
                    W(436) == 1 ? "identified deauth reason" : "received acknowledgment");
            }
            if (!ROOT) {
                ROOT = 1;
                esp_mesh_flush_upstream_packets();
                s_mesh_last_layer = 1;
                CONNECTED = 0;
                mesh_connect_to_router(34);
                esp_mesh_send_event_internal(16, NULL, 0);
            }
            break;

        case 35:
            if (g_mesh_ie[57] != B(436)) {
                INFO_LOG {
                    ts = log_time();
                    name = nwk_event_id2str(EVENT);
                    LOG("I (%d) %s: <%s>toDS:%d\n", name, B(436));
                }
                g_mesh_ie[57] = B(436);
                publish_ie();
                SW(304, 11);
                SW(308, g_mesh_ie[57]);
                NOTICE(11, 4);
            }
            break;

        case 36:
            if (W(436) == 1 && (!ROOT || !(g_mesh_ext_cfg[196] & 2)))
                mesh_connect_to_router(36);
            else
                mesh_nwk_manual_networking(P(436));
            break;

        case 37: {
            uint32_t child = W(440);
            int index = (int8_t)child;
            B(191) = (uint8_t)index;
            rec = g_mesh_rmv_opt + 7 * index;
            if (!rd32(rec + 3))
                break;
            n = B(436);
            if (n != 1 && CONNECTED && n != 7) {
                SET_NEXT(n ? id : 0);
                if (esp_mesh_send_rmv_announcement((uint8_t)child, rec, P(616))) {
                    LOCK(0x152d);
                    retail_memset(g_mesh_conn + 64 * (int8_t)B(191) + 40, 0, 24);
                    UNLOCK(0x1530);
                }
                SET_NEXT(48);
                break;
            }
            LOCK(0x153f);
            int slot = (int8_t)B(191);
            result = 0;
            if (g_mesh_conn[64 * slot + 40]) {
                data = (uint8_t *)(uintptr_t)rd32(rec + 3);
                n = g_mesh_topology ? 8 : 151;
                result = esp_mesh_remove_nonassociated_children(slot, data + n + 2, rd16(data + n));
                retail_memset(g_mesh_conn + 64 * (int8_t)B(191) + 40, 0, 24);
            }
            UNLOCK(0x155d);
            if (result == 0x4032) {
                update_capacity();
                if ((log = logger()) != 0) {
                    ts = log_time();
                    name = nwk_event_id2str(EVENT);
                    log(2, tag, "W (%d) %s: [%s,%d] <%s>layer:%d, assoc:%d, capacity(self:%d, layer2:%d, root:%d), err:0x%x\n",
                        ts, tag, source, 0x1561, name, current_layer(), g_mesh_ie[17],
                        rd16(g_mesh_ie + 22), rd16(g_mesh_ie + 24), rd16(g_mesh_ie + 20), result);
                }
            }
            mesh_free((void *)(uintptr_t)rd32(rec + 3), task_name, 0x1568);
            rec[3] = rec[4] = rec[5] = rec[6] = 0;
            break;
        }

        case 38:
            n = B(436);
            if (n != fixed) {
                g_is_root_fixed = (uint8_t)n;
                SW(304, 18);
                B(308) = (uint8_t)n;
                NOTICE(18, 1);
                fixed = n;
                flags = g_mesh_ie[30];
                if (((flags >> 6) & 1) != n) {
                    g_mesh_ie[30] = (uint8_t)(n ? flags | 64 : flags & ~64u);
                    publish_ie();
                }
            }
            break;

        case 39:
            mesh_nwk_io_process(P(436));
            esp_mesh_io_sem_signal();
            break;

        case 40:
            if (B(436)) {
                esp_mesh_parent_reselect(40, 2);
            } else {
                n = H(440);
                s_mesh_beacon_interval = n;
                mesh_adjust_passive_scan_time(n);
            }
            break;

        case 41:
            INFO_LOG {
                ts = log_time();
                LOG("I (%d) %s: <conflict>eliminate redundant roots, %d seconds\n", W(436));
            }
            if (!ROOT)
                candidate_monitor_timer_start(41, 0);
            break;

        case 42:
            s_mesh_running_channel = B(436);
            SW(304, 2);
            B(308) = B(436);
            NOTICE(2, 1);
            break;

        case 43:
            mesh_nwk_process_look_for_network(P(432), P(616), P(304), P(200));
            break;

        case 44:
            INFO_LOG {
                ts = log_time();
                name = nwk_event_id2str(EVENT);
                LOG("I (%d) %s: <%s>new router bssid:%02x:%02x:%02x:%02x:%02x:%02x\n",
                    name, MAC(P(436)));
            }
            esp_mesh_set_router_bssid(P(436));
            retail_memcpy(g_mesh_ext_cfg + 190, P(436), 6);
            g_mesh_ext_cfg[196] |= 1;
            break;

        default:
            break;
        }

        if (EVENT == 16)
            signal_group(g_mesh_stop_event_group, 256);
        if (EVENT == 10)
            signal_group(g_mesh_stop_event_group, 128);

    push_next:
        if (NEXT != 48)
            esp_mesh_push_to_nwk_queue(P(616), 0);
    } while (is_nwk_running);

    /* Retail frees every pending removal-announcement buffer (11 records of 7
     * bytes, pointer at +3) before tearing down the timers. */
    for (int8_t i = 0; i <= 10; i = (int8_t)(i + 1)) {
        B(191) = (uint8_t)i;
        rec = g_mesh_rmv_opt + 7 * i;
        if (rd32(rec + 3)) {
            mesh_free((void *)(uintptr_t)rd32(rec + 3), task_name, 0x15d5);
            rec[3] = rec[4] = rec[5] = rec[6] = 0;
        }
    }

    s_mesh_scan_req = 0;
    s_mesh_scan_done = 1;
    mesh_nwk_delete_timers();
    CONNECTED = 0;
    signal_group(g_mesh_stop_event_group, 1);
    mesh_nwk_task = NULL;
    return ((uint32_t (*)(void *))g_osi_funcs_p[38])(NULL);
}
