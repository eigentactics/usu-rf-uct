/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint16_t g_mesh_max_layer;
extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_ie[58];
extern uint8_t g_is_root_fixed;
extern uint8_t g_mesh_ext_vote_state[28];
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t s_mesh_running_channel;
extern uint8_t s_is_parent_set;
extern uint8_t g_mesh_last_parent[116];
extern uint8_t g_mesh_last_parent_ie[58];

/* These accesses are to the symbol storage itself, not to a pointee. */
extern volatile uint16_t mesh_chain_halves[2] __asm__("g_mesh_chain");
extern volatile uint16_t mesh_last_chain_halves[2] __asm__("g_mesh_last_parent_chain");

extern void *mesh_malloc(size_t, const char *, int);
extern void mesh_free(void *, const char *, int);
extern void mesh_set_ie_clone(void) __asm__("esp_mesh_set_ie.constprop.0.isra.0");
extern uint32_t esp_wifi_get_config(int, void *);
extern uint32_t esp_wifi_set_config(int, const void *);
extern uint32_t esp_wifi_disconnect(void);
extern void mesh_update_current_parent(void *);
extern void esp_mesh_sta_connect(const char *, int);

/* Keep the library calls explicit rather than expanding them as builtins. */
extern void *call_memset(void *, int, size_t) __asm__("memset");
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_osi_u32_fn)(void);

enum {
    OSI_FREE_HEAP = 184 / 4,
    OSI_LOG = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4
};

static const char function_name[] = "mesh_connect_to_candidate";
static const char log_tag[] = "mesh";
static const char source_file[] = "mesh_parent.c";

static mesh_log_fn get_logger(void **osi)
{
    return osi ? (mesh_log_fn)osi[OSI_LOG] : (mesh_log_fn)0;
}

static int candidate_layer(const uint8_t *candidate)
{
    return (int)candidate[0] | ((int)candidate[1] << 8);
}

uint32_t mesh_connect_to_candidate(void *candidate_arg, void *unused_arg,
                                   uint32_t unused_2, uint32_t unused_3)
{
    const uint8_t *candidate = candidate_arg;
    _Alignas(4) uint8_t parent[108];

    (void)unused_arg;
    (void)unused_2;
    (void)unused_3;

    if (!candidate) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            mesh_log_fn log = get_logger(osi);
            if (log) {
                int timestamp = (int)((mesh_osi_u32_fn)osi[OSI_LOG_TIMESTAMP])();
                log(3, log_tag, "I (%d) %s: %s %u null args\n",
                    timestamp, log_tag, source_file, 952u);
            }
        }
        return UINT32_C(0x4008);
    }

    call_memset(parent, 0, sizeof parent);
    uint8_t *config = mesh_malloc(184, function_name, 957);
    if (!config) {
        void **osi = g_osi_funcs_p;
        mesh_log_fn log = get_logger(osi);
        if (log) {
            int timestamp = (int)((mesh_osi_u32_fn)osi[OSI_LOG_TIMESTAMP])();
            int heap = (int)((mesh_osi_u32_fn)g_osi_funcs_p[OSI_FREE_HEAP])();
            log(1, log_tag,
                "E (%d) %s: [%s,%d] malloc wifi_config(size:%d)fail, heap:%d\n",
                timestamp, log_tag, source_file, 959, 184, heap);
        }
        return UINT32_MAX;
    }

    int max_parent_layer = (int)g_mesh_max_layer - 1;
    int layer = candidate_layer(candidate);
    if (g_mesh_topology == 0) {
        layer &= 0xff;
        g_mesh_ie[14] = (uint8_t)(max_parent_layer - layer);
        g_mesh_ie[15] = (uint8_t)(layer + 1);
    } else {
        mesh_chain_halves[0] = (uint16_t)(max_parent_layer - layer);
        mesh_chain_halves[1] = (uint16_t)(layer + 1);
    }

    if (!g_is_root_fixed) {
        uint8_t vote_flags = g_mesh_ext_vote_state[0];
        uint8_t ie_flags = g_mesh_ie[30];
        g_mesh_ie[50] = 0;
        g_mesh_ext_vote_state[0] = (uint8_t)(vote_flags & ~3u);
        g_mesh_ie[30] = (uint8_t)(ie_flags & ~2u);
    }
    g_mesh_ie[30] &= (uint8_t)~16u;
    mesh_set_ie_clone();

    const uint8_t *bssid = candidate + 9;
    const uint8_t *ssid = candidate + 15;
    esp_wifi_get_config(0, config);
    call_memcpy(config, ssid, 32);
    config[100] = 1;
    call_memcpy(config + 101, bssid, 6);
    call_memcpy(config + 32, g_mesh_ext_cfg + 116, 64);
    uint8_t channel = s_mesh_running_channel;
    uint32_t log_level = g_log_level;
    config[107] = channel;

    if (log_level > 2u) {
        void **osi = g_osi_funcs_p;
        mesh_log_fn log = get_logger(osi);
        if (log) {
            int timestamp = (int)((mesh_osi_u32_fn)osi[OSI_LOG_TIMESTAMP])();
            int selected_layer = candidate_layer(candidate);
            int last_layer = g_mesh_topology == 0
                           ? g_mesh_last_parent_ie[15]
                           : mesh_last_chain_halves[1];
            log(3, log_tag,
                "I (%d) %s: %d[switch]choose candidate:"
                "%02x:%02x:%02x:%02x:%02x:%02x<layer:%d, rssi:%d, assoc:%d>, "
                "parent:%02x:%02x:%02x:%02x:%02x:%02x<layer:%d, rssi:%d, assoc:%d>\n",
                timestamp, log_tag, 980,
                (unsigned)bssid[0], (unsigned)bssid[1], (unsigned)bssid[2],
                (unsigned)bssid[3], (unsigned)bssid[4], (unsigned)bssid[5],
                selected_layer, (int)(int8_t)candidate[2], (int)candidate[3],
                (unsigned)g_mesh_last_parent[0], (unsigned)g_mesh_last_parent[1],
                (unsigned)g_mesh_last_parent[2], (unsigned)g_mesh_last_parent[3],
                (unsigned)g_mesh_last_parent[4], (unsigned)g_mesh_last_parent[5],
                last_layer, (int)(int8_t)g_mesh_last_parent[44],
                (int)g_mesh_last_parent_ie[17]);
            log_level = g_log_level;
        }

        if (log_level > 2u) {
            osi = g_osi_funcs_p;
            log = get_logger(osi);
            if (log) {
                int timestamp = (int)((mesh_osi_u32_fn)osi[OSI_LOG_TIMESTAMP])();
                log(3, log_tag,
                    "I (%d) %s: %d[SWITCH]connect to candidate:%s, rssi:%d, "
                    "%02x:%02x:%02x:%02x:%02x:%02x[layer:%d, assoc:%d]\n",
                    timestamp, log_tag, 991, (const char *)ssid,
                    (int)(int8_t)candidate[2],
                    (unsigned)config[101], (unsigned)config[102],
                    (unsigned)config[103], (unsigned)config[104],
                    (unsigned)config[105], (unsigned)config[106],
                    candidate_layer(candidate), (int)candidate[3]);
            }
        }
    }

    parent[44] = candidate[2];
    call_memcpy(parent, bssid, 6);
    call_memcpy(parent + 6, ssid, 32);
    mesh_update_current_parent(parent);

    uint32_t disconnect_result = esp_wifi_disconnect();
    esp_wifi_set_config(0, config);
    s_is_parent_set = 1;
    mesh_free(config, function_name, 1006);
    if (disconnect_result != 0)
        esp_mesh_sta_connect(function_name, 1008);

    return 0;
}
