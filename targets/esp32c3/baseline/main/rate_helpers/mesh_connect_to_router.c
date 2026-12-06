/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint16_t g_mesh_max_layer;
extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_ie[58];
extern void *g_mesh_chain;
extern uint8_t g_is_root_fixed;
extern uint8_t g_mesh_self_map_addr[6];
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t s_mesh_running_channel;
extern uint8_t g_mesh_current_parent[92];
extern uint8_t g_mesh_last_parent[116];
extern uint32_t g_log_level;
extern uint8_t s_is_parent_set;
extern uint8_t g_is_wifi_disconnecting;
extern void **g_osi_funcs_p;

extern void *mesh_malloc(size_t, const char *, int);
extern void mesh_free(void *, const char *, int);
extern void esp_wifi_vnd_mesh_set(uint8_t *, void **);
extern int32_t esp_wifi_get_config(int, void *);
extern int32_t esp_wifi_set_config(int, const void *);
extern int32_t esp_wifi_disconnect(void);
extern void esp_mesh_sta_connect(const char *, int);
extern void clear_parent(void)
    __asm__("esp_mesh_clear_parent.constprop.0.isra.0");

/* Keep these as external calls even for constant sizes. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");
extern void *fill_bytes(void *, int, size_t) __asm__("memset");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t (*osi_u32_fn)(void);
typedef void (*osi_log_fn)(unsigned, const char *, const char *, ...);

uint32_t mesh_connect_to_router(uint32_t reason)
{
    static const char function_name[] = "mesh_connect_to_router";
    static const char tag[] = "mesh";
    static const char source_file[] = "mesh_parent.c";
    static const char alloc_format[] =
        "E (%d) %s: [%s,%d] malloc wifi_config(size:%d)fail, heap:%d\n";
    static const char waive_format[] =
        "I (%d) %s: [WAIVE]new voted, connect to router:%s, "
        "%02x:%02x:%02x:%02x:%02x:%02x\n";
    static const char config_format[] =
        "I (%d) %s: [CONFIG]connect to router:%s, "
        "%02x:%02x:%02x:%02x:%02x:%02x\n";

    uint8_t *config = mesh_malloc(184, function_name, 474);
    if (config == NULL) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            osi_log_fn log = (osi_log_fn)osi[83];
            if (log != NULL) {
                uint32_t timestamp = ((osi_u32_fn)osi[85])();
                uint32_t heap = ((osi_u32_fn)g_osi_funcs_p[46])();
                log(1, tag, alloc_format, (int)timestamp, tag, source_file,
                    476, 184, (int)heap);
            }
        }
        return UINT32_MAX;
    }

    uint16_t layers = (uint16_t)(g_mesh_max_layer - 1);
    if (g_mesh_topology == 0) {
        g_mesh_ie[14] = (uint8_t)layers;
        g_mesh_ie[15] = 1;
    } else {
        /* The two halfwords occupy the g_mesh_chain symbol itself. */
        unsigned char *chain = (unsigned char *)&g_mesh_chain;
        *(volatile alias_u16 *)(chain + 0) = layers;
        *(volatile alias_u16 *)(chain + 2) = 1;
    }

    uint8_t rssi = g_mesh_ie[44];
    g_mesh_ie[21] = 0;
    g_mesh_ie[23] = 0;
    g_mesh_ie[28] = rssi;
    g_mesh_ie[37] = rssi;
    g_mesh_ie[20] = 1;
    g_mesh_ie[22] = 1;
    g_mesh_ie[24] = 0;
    g_mesh_ie[25] = 0;
    g_mesh_ie[7] = 0;
    if ((reason == 39 || reason == 36) && g_is_root_fixed != 0) {
        g_mesh_ie[7] = 1;
        g_mesh_ie[30] &= 0xf7u;
    }

    copy_bytes(g_mesh_ie + 31, g_mesh_self_map_addr, 6);
    g_mesh_ie[30] &= 0xfdu;
    esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);

    esp_wifi_get_config(0, config);
    copy_bytes(config, g_mesh_ext_cfg + 12, 32);
    uint8_t *bssid = config + 101;
    if ((g_mesh_ext_cfg[196] & 1u) != 0) {
        config[100] = 1;
        copy_bytes(bssid, g_mesh_ext_cfg + 190, 6);
    } else {
        config[100] = 0;
        fill_bytes(bssid, 0, 6);
    }
    copy_bytes(config + 32, g_mesh_ext_cfg + 51, 64);
    config[107] = s_mesh_running_channel;

    copy_bytes(g_mesh_current_parent, bssid, 6);
    copy_bytes(g_mesh_last_parent, bssid, 6);
    copy_bytes(g_mesh_current_parent + 6, config, 32);

    int32_t disconnect_status = esp_wifi_disconnect();
    clear_parent();

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            osi_log_fn log = (osi_log_fn)osi[83];
            if (log != NULL) {
                uint32_t timestamp = ((osi_u32_fn)osi[85])();
                log(3, tag, reason == 34 ? waive_format : config_format,
                    (int)timestamp, tag, (const char *)config,
                    (unsigned)bssid[0], (unsigned)bssid[1], (unsigned)bssid[2],
                    (unsigned)bssid[3], (unsigned)bssid[4], (unsigned)bssid[5]);
            }
        }
    }

    esp_wifi_set_config(0, config);
    s_is_parent_set = 1;
    mesh_free(config, function_name, 539);
    if (disconnect_status != 0)
        esp_mesh_sta_connect(function_name, 541);
    else
        g_is_wifi_disconnecting = 1;

    return 0;
}
