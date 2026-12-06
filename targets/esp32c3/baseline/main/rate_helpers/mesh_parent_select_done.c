/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t g_is_root_fixed;
extern uint32_t g_log_level;
extern uint8_t g_mesh_cfg_switch_parent[20];
extern void *g_mesh_chain;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_ext_vote_state[28];
extern uint8_t g_mesh_ie[58];
extern uint32_t g_mesh_init_ps_type;
extern uint32_t g_mesh_is_root;
extern uint16_t g_mesh_max_layer;
extern uint8_t g_mesh_self_map_addr[6];
extern uint32_t g_mesh_topology;
extern void **g_osi_funcs_p;
extern uint8_t mesh_ps_cnt[6];
extern uint8_t mesh_w51_cnx_backoff_30;
extern uint8_t s_is_parent_set;
extern uint8_t s_parent_cyclic_list[8];
extern uint8_t s_parent_idle_list[8];
extern uint8_t s_parent_map_list[8];
extern uint8_t s_parent_root_children_list[8];
extern uint8_t s_vote_expire_list[8];
extern uint8_t s_vote_invalid_list[8];

extern uint32_t esp_mesh_is_roots_found(void);
extern void esp_mesh_set_beacon_interval(unsigned);
extern void mesh_set_root_candidate_ie(const void *, int, unsigned, unsigned);
extern void mesh_set_ie(void) __asm__("esp_mesh_set_ie.constprop.0.isra.0");
extern void *mesh_malloc(size_t, const char *, unsigned);
extern void mesh_free(void *, const char *, unsigned);
extern void esp_mesh_push_to_nwk_queue(void *, unsigned);
extern int esp_wifi_get_config(unsigned, void *);
extern int esp_wifi_set_config(unsigned, void *);
extern void esp_mesh_set_router_bssid(const void *);
extern void esp_mesh_get_router_bssid(void *);
extern void mesh_update_current_parent(void *);
extern uint32_t esp_wifi_disconnect(void);
extern void esp_mesh_ap_list_clear(void *);
extern void esp_mesh_sta_connect(const char *, unsigned);

/* Keep the library calls explicit, including those with constant lengths. */
extern void *call_memset(void *, int, size_t) __asm__("memset");
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int call_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern size_t call_strnlen(const char *, size_t) __asm__("strnlen");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint16_t load16(const void *p)
{
    return *(const alias_u16 *)p;
}

static uint32_t load32(const void *p)
{
    return *(const alias_u32 *)p;
}

static void store16(void *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

static void store32(void *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static unsigned local_layer(uint32_t topology)
{
    return topology ? load16((const uint8_t *)&g_mesh_chain + 2)
                    : g_mesh_ie[15];
}

static void set_local_layers(uint32_t topology, unsigned capacity,
                             unsigned layer)
{
    if (topology) {
        uint8_t *chain = (uint8_t *)&g_mesh_chain;
        store16(chain, (uint16_t)capacity);
        store16(chain + 2, (uint16_t)layer);
    } else {
        g_mesh_ie[14] = (uint8_t)capacity;
        g_mesh_ie[15] = (uint8_t)layer;
    }
}

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*osi_word_fn)(void);

static mesh_log_fn begin_log(int enabled, uint32_t *timestamp)
{
    if (enabled) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[332 / 4];
            if (log != NULL) {
                *timestamp = ((osi_word_fn)osi[340 / 4])();
                return log;
            }
        }
    }
    return NULL;
}

static const char tag[] = "mesh";
static const char file[] = "mesh_parent.c";
static const char function_name[] = "mesh_parent_select_done";

uint32_t mesh_parent_select_done(void *arg0, void *arg1, void *arg2, void *arg3)
{
    uint8_t *selection = arg0;
    uint32_t timestamp;
    mesh_log_fn log;
    (void)arg3;

    if (selection == NULL) {
        log = begin_log(g_log_level > 2, &timestamp);
        if (log != NULL)
            log(3, tag, "I (%d) %s: %s %u null args\n",
                timestamp, tag, file, 1488u);
        return 0x4008u;
    }

    const uint8_t *parent_ie = (const uint8_t *)(uintptr_t)load32(selection + 92);
    const uint8_t *router = (const uint8_t *)(uintptr_t)load32(selection + 96);
    const int selecting_root = parent_ie == NULL;
    uint32_t queue_item[46];
    unsigned parent_layer = 0;
    unsigned parent_capacity = 0;

    call_memset(queue_item, 0, sizeof queue_item);
    uint32_t roots_found = esp_mesh_is_roots_found();

    if (selecting_root) {
        esp_mesh_set_beacon_interval(g_mesh_init_ps_type ? 300u : 100u);
        set_local_layers(g_mesh_topology, (unsigned)g_mesh_max_layer - 1u, 1u);
        int rssi = (int8_t)g_mesh_ie[29];
        g_mesh_ie[30] = (uint8_t)((g_mesh_ie[30] & ~0x08u) | 0x04u);
        mesh_set_root_candidate_ie(g_mesh_self_map_addr, rssi, 0, 0);
    } else {
        uint32_t topology = g_mesh_topology;
        if (topology) {
            parent_layer = load16(selection + 102);
            parent_capacity = load16(selection + 100);
        } else {
            parent_layer = parent_ie[15];
            parent_capacity = parent_ie[14];
        }

        if (parent_layer == 1 &&
            (int8_t)selection[44] < (int32_t)load32(g_mesh_cfg_switch_parent + 16)) {
            uint8_t count = (uint8_t)(mesh_w51_cnx_backoff_30 + 1u);
            mesh_w51_cnx_backoff_30 = count;
            if (count <= 3) {
                queue_item[0] = 6;
                esp_mesh_push_to_nwk_queue(queue_item, 0);
                log = begin_log(g_log_level > 2, &timestamp);
                if (log != NULL)
                    log(3, tag,
                        "I (%d) %s: [BACKOFF]%d, parent %02x:%02x:%02x:%02x:%02x:%02x, rssi:%d, threshold:%d\n\n",
                        timestamp, tag, (int)mesh_w51_cnx_backoff_30,
                        selection[0], selection[1], selection[2],
                        selection[3], selection[4], selection[5],
                        (int8_t)selection[44],
                        (int32_t)load32(g_mesh_cfg_switch_parent + 16));
                return UINT32_MAX;
            }
        }

        set_local_layers(topology, (unsigned)g_mesh_max_layer - 1u - parent_layer,
                         parent_layer + 1u);
        g_mesh_ie[57] = parent_ie[57];
        if (g_is_root_fixed &&
            call_memcmp(parent_ie + 31, MESH_ZERO_ADDR, 6) != 0)
            call_memcpy(g_mesh_ie + 31, parent_ie + 31, 6);

        if (roots_found)
            mesh_set_root_candidate_ie(parent_ie + 31, (int8_t)parent_ie[37], 0, 0);
        else
            mesh_set_root_candidate_ie(NULL, 0, 0, 0);
    }

    unsigned layer = local_layer(g_mesh_topology);
    g_mesh_ie[20] = (uint8_t)(layer == 1);
    g_mesh_ie[24] = (uint8_t)(layer == 2);
    g_mesh_ie[21] = 0;
    g_mesh_ie[22] = 1;
    g_mesh_ie[23] = 0;
    g_mesh_ie[25] = 0;
    g_mesh_ie[7] = 0;
    if (roots_found && !selecting_root) {
        uint8_t low = parent_ie[20];
        uint8_t high = parent_ie[21];
        g_mesh_ie[20] = low;
        g_mesh_ie[21] = high;
    }
    g_mesh_ie[46] = 0;
    g_mesh_ie[47] = 0;
    g_mesh_ie[48] = 0;
    g_mesh_ie[49] = 0;
    g_mesh_ie[45] = 0;
    g_mesh_ie[28] = selection[44];
    if (!g_is_root_fixed) {
        uint8_t vote_flags = g_mesh_ext_vote_state[0];
        uint8_t ie_flags = g_mesh_ie[30];
        g_mesh_ie[50] = 0;
        g_mesh_ext_vote_state[0] = (uint8_t)((vote_flags & ~3u) | 2u);
        g_mesh_ie[30] = (uint8_t)(ie_flags & ~0x02u);
    }
    g_mesh_ie[30] &= (uint8_t)~0x10u;
    mesh_set_ie();

    uint8_t *config = mesh_malloc(184, function_name, 1568);
    if (config == NULL) {
        log = begin_log(1, &timestamp);
        if (log != NULL) {
            uint32_t heap = ((osi_word_fn)g_osi_funcs_p[184 / 4])();
            log(1, tag,
                "E (%d) %s: [%s,%d] malloc wifi_config(size:%d)fail, heap:%d\n",
                timestamp, tag, file, 1570, 184, heap);
        }
        queue_item[0] = 6;
        esp_mesh_push_to_nwk_queue(queue_item, 0);
        return UINT32_MAX;
    }

    esp_wifi_get_config(0, config);
    config[107] = selection[39];
    call_memcpy(config, selection + 6, 32);
    config[100] = 1;
    call_memcpy(config + 101, selection, 6);

    if (selecting_root && !(g_mesh_ext_cfg[196] & 0x02u)) {
        esp_mesh_set_router_bssid(selection);
        call_memcpy(g_mesh_ext_cfg + 190, selection, 6);
        g_mesh_ext_cfg[196] |= 0x01u;
    }

    call_memcpy(config + 32, g_mesh_ext_cfg + 116, 64);
    if (selecting_root) {
        size_t len = call_strnlen((const char *)g_mesh_ext_cfg + 12, 32);
        if (call_memcmp(g_mesh_ext_cfg + 12, selection + 6, len) == 0)
            call_memcpy(config + 32, g_mesh_ext_cfg + 51, 64);
    }

    store32(config + 120,
            !selecting_root || (g_mesh_ext_cfg[196] & 0x02u)
                ? load32(g_mesh_ext_cfg + 200)
                : load32(selection + 48));

    log = begin_log(g_log_level > 2, &timestamp);
    if (log != NULL) {
        int reported_layer = selecting_root ? 0 : (int)local_layer(g_mesh_topology) - 1;
        int assoc = selecting_root ? 0 : parent_ie[17];
        int my_votes = g_mesh_ie[20] | ((int)g_mesh_ie[21] << 8);
        log(3, tag,
            "I (%d) %s: [DONE]connect to %s:%s, channel:%d, rssi:%d, "
            "%02x:%02x:%02x:%02x:%02x:%02x[layer:%d, assoc:%d], "
            "my_vote_num:%d/voter_num:%d, rc[%02x:%02x:%02x:%02x:%02x:%02x/%d/%d]%s\n",
            timestamp, tag, selecting_root ? "router" : "parent",
            (const char *)config, config[107], (int8_t)g_mesh_ie[28],
            config[101], config[102], config[103], config[104], config[105], config[106],
            reported_layer, assoc, (int)(uintptr_t)arg1, (int)(uintptr_t)arg2,
            g_mesh_ie[31], g_mesh_ie[32], g_mesh_ie[33],
            g_mesh_ie[34], g_mesh_ie[35], g_mesh_ie[36],
            (int8_t)g_mesh_ie[37], my_votes,
            (g_mesh_ie[30] & 0x02u) ? "voting" : "");
    }

    if (!selecting_root && parent_layer >= g_mesh_max_layer) {
        log = begin_log(g_log_level > 2, &timestamp);
        if (log != NULL)
            log(3, tag,
                "I (%d) %s: unexpected selection, parent(type:%d, layer:%d, "
                "layer_cap:%d, g_mesh_max_layer:%d)\n",
                timestamp, tag, parent_ie[7], (int)parent_layer,
                (int)parent_capacity, (int)g_mesh_max_layer);

        log = begin_log(1, &timestamp);
        if (log != NULL)
            log(1, tag, "E (%d) %s: [%s,%d] pandora\n\n",
                timestamp, tag, file, 1624);
    }

    if (router != NULL) {
        uint8_t current_bssid[6] = {0};
        const uint8_t *bssid = router + 7;
        esp_mesh_get_router_bssid(current_bssid);
        if (call_memcmp(current_bssid, bssid, 6) != 0) {
            log = begin_log(g_log_level > 2, &timestamp);
            if (log != NULL)
                log(3, tag,
                    "I (%d) %s: set router bssid:%02x:%02x:%02x:%02x:%02x:%02x\n",
                    timestamp, tag, bssid[0], bssid[1], bssid[2],
                    bssid[3], bssid[4], bssid[5]);
            esp_mesh_set_router_bssid(bssid);
            call_memcpy(g_mesh_ext_cfg + 190, bssid, 6);
            g_mesh_ext_cfg[196] |= 0x01u;
        }
    } else if (!selecting_root) {
        store16(g_mesh_ext_cfg + 192, 0);
        store16(g_mesh_ext_cfg + 194, 0);
        store16(g_mesh_ext_cfg + 190, 0);
        g_mesh_ext_cfg[196] &= (uint8_t)~0x01u;
    }

    mesh_update_current_parent(selection);
    ((uint8_t *)&g_mesh_is_root)[0] = (uint8_t)selecting_root;
    uint32_t disconnect_result = esp_wifi_disconnect();
    esp_wifi_set_config(0, config);
    s_is_parent_set = 1;
    mesh_free(config, function_name, 1651);

    store32(mesh_ps_cnt, 0);
    store16(mesh_ps_cnt + 4, 0);
    mesh_w51_cnx_backoff_30 = 0;
    esp_mesh_ap_list_clear(s_parent_cyclic_list);
    esp_mesh_ap_list_clear(s_parent_idle_list);
    esp_mesh_ap_list_clear(s_parent_map_list);
    esp_mesh_ap_list_clear(s_vote_expire_list);
    esp_mesh_ap_list_clear(s_vote_invalid_list);
    esp_mesh_ap_list_clear(s_parent_root_children_list);
    if (disconnect_result != 0)
        esp_mesh_sta_connect(function_name, 1671);
    return 0;
}
