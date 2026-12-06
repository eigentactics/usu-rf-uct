/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint32_t g_mesh_topology;
extern uint32_t g_log_level;
extern uint8_t g_mesh_ie[58];
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_ext_vote_state[28];
extern uint8_t g_mesh_self_sta_addr[6];
extern uint8_t g_is_wifi_connected;
extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t s_vote_expire_list[8];
extern uint8_t s_parent_idle_list[8];
extern uint8_t s_parent_map_list[8];
extern uint16_t s_mesh_last_layer;
extern uint32_t s_vote_scan_times;
extern uint8_t vote_log_time_stop[8];
extern void *g_mesh_chain;
extern void **g_osi_funcs_p;

extern void *mesh_malloc(size_t, const char *, unsigned);
extern void mesh_free(void *, const char *, unsigned);
extern void esp_mesh_flush_scan_result(void);
extern void esp_mesh_ie_update_rssi(void);
extern int esp_wifi_scan_get_cur_ap_info(unsigned, int32_t *);
extern int esp_wifi_scan_get_cur_ap_record(unsigned, void *, void *);
extern void esp_mesh_ap_list_clear_expire(void *, void *);
extern int esp_mesh_is_same_router(const void *);
extern void mesh_parent_insert_candidate(void *, unsigned, void *);
extern void esp_mesh_ap_enqueue(void *, void *);
extern void esp_mesh_send_stop_vote(void);
extern void esp_wifi_vnd_mesh_set(void *, void *);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*osi_u32_fn)(void);
typedef int64_t (*osi_time_fn)(void);
typedef uint32_t mesh_word __attribute__((__may_alias__));

enum {
    OSI_FREE_HEAP = 184 / 4,
    OSI_TIME = 264 / 4,
    OSI_LOG = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4
};

struct mesh_scan_record {
    uint8_t ap[92];
    uint8_t *ie;
    uint8_t *router_ie;
    uint8_t topology_data[4];
    uint8_t tail[4];
};

_Static_assert(sizeof(struct mesh_scan_record) == 108, "RV32 scan record size");
_Static_assert(offsetof(struct mesh_scan_record, ie) == 92, "IE offset");
_Static_assert(offsetof(struct mesh_scan_record, router_ie) == 96, "router IE offset");
_Static_assert(offsetof(struct mesh_scan_record, topology_data) == 100,
               "topology data offset");

static const char mesh_tag[] = "mesh";
static const char mesh_source_file[] = "mesh_parent.c";

uint32_t esp_mesh_scan_done_vote(uint32_t channel, uint32_t stop_out)
{
    unsigned scan_type = g_mesh_topology ? 16u : 1u;
    size_t ie_size = scan_type == 16u ? 62u : 58u;
    size_t buffer_size = ie_size + 13u;
    uint8_t *buffer = mesh_malloc(buffer_size, __func__, 0x1650);

    if (buffer == NULL) {
        void **osi = g_osi_funcs_p;
        mesh_log_fn log = osi ? (mesh_log_fn)osi[OSI_LOG] : NULL;

        if (log) {
            uint32_t stamp = ((osi_u32_fn)osi[OSI_LOG_TIMESTAMP])();
            uint32_t heap = ((osi_u32_fn)g_osi_funcs_p[OSI_FREE_HEAP])();

            log(1, mesh_tag,
                "E (%d) %s: [%s,%d] malloc ie_len(size:%d)fail, heap:%d\n",
                stamp, mesh_tag, mesh_source_file, 0x1652, buffer_size, heap);
        }
        esp_mesh_flush_scan_result();
        return 0;
    }

    esp_mesh_ie_update_rssi();

    uint32_t ap_count = 0;
    uint32_t other_id = 0;
    uint32_t other_router = 0;
    uint32_t root_count = 0;
    unsigned router_found = 0;

    for (;;) {
        int32_t length = 0;
        struct mesh_scan_record record;

        if (esp_wifi_scan_get_cur_ap_info(scan_type, &length) != 0)
            break;

        memset(&record, 0, sizeof(record));
        if (length > 0) {
            memset(buffer, 0, buffer_size);
            record.ie = buffer;
            if (length == (int32_t)buffer_size)
                record.router_ie = buffer + ie_size;
        }

        if (esp_wifi_scan_get_cur_ap_record(scan_type, &record, buffer) != 0) {
            void **osi = g_osi_funcs_p;
            mesh_log_fn log = osi ? (mesh_log_fn)osi[OSI_LOG] : NULL;

            if (log) {
                uint32_t stamp = ((osi_u32_fn)osi[OSI_LOG_TIMESTAMP])();
                log(1, mesh_tag, "E (%d) %s: [%s,%d] pandora\n\n",
                    stamp, mesh_tag, mesh_source_file, 0x1670);
            }
        }

        ++ap_count;
        if (length == 0) {
            if ((g_mesh_ext_cfg[196] & 1u) &&
                memcmp(record.ap, g_mesh_ext_cfg + 190, 6) == 0) {
                mesh_parent_insert_candidate(&record, 1, s_parent_map_list);
                router_found = 1;
            }
            continue;
        }

        esp_mesh_ap_list_clear_expire(s_vote_expire_list, &record);
        if (g_mesh_topology)
            memcpy(record.topology_data, buffer + 58, 4);

        if (memcmp(buffer + 8, g_mesh_ie + 8, 6) != 0) {
            ++other_id;
            continue;
        }

        if (!(g_mesh_ext_cfg[196] & 2u) &&
            !esp_mesh_is_same_router(record.router_ie)) {
            if ((g_mesh_ext_cfg[196] & 2u) ||
                (!g_mesh_ext_cfg[115] &&
                 memcmp(g_mesh_ext_cfg + 45, MESH_ZERO_ADDR, 6) != 0)) {
                ++other_router;
                continue;
            }
        }

        unsigned type = buffer[7];
        if (type == 0) {
            esp_mesh_ap_enqueue(s_parent_idle_list, &record);
        } else {
            if (type == 1)
                ++root_count;
            mesh_parent_insert_candidate(&record, 1, s_parent_map_list);
        }
    }

    mesh_free(buffer, __func__, 0x16b9);

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        mesh_log_fn log = osi ? (mesh_log_fn)osi[OSI_LOG] : NULL;

        if (log) {
            uint32_t stamp = ((osi_u32_fn)osi[OSI_LOG_TIMESTAMP])();
            const uint8_t *router = g_mesh_ext_cfg + 190;

            log(3, mesh_tag,
                "I (%d) %s: [VOTE][ch:%d]AP:%d, other(ID:%d, RD:%d), "
                "idle:%d, mAP:%d, root:%d, [Layer:%d]"
                "[%02x:%02x:%02x:%02x:%02x:%02x]%s%s%s%s\n",
                stamp, mesh_tag, channel, ap_count, other_id, other_router,
                s_parent_idle_list[4], s_parent_map_list[4], root_count,
                s_mesh_last_layer,
                router[0], router[1], router[2], router[3], router[4], router[5],
                router_found ? "router found" : "",
                (g_mesh_ie[30] & 2u) ? "[VOTING]" : "",
                g_mesh_ie[7] == 0 ? "[IDLE]" : "",
                g_is_wifi_connected ? "" : "[Disconnected]");
        }
    }

    if (*(const mesh_word *)(g_mesh_ext_vote_state + 20) == 2 && root_count) {
        esp_mesh_send_stop_vote();

        uint64_t stop_time = (uint64_t)((osi_time_fn)g_osi_funcs_p[OSI_TIME])();
        *(mesh_word *)(vote_log_time_stop + 0) = (uint32_t)stop_time;
        *(mesh_word *)(vote_log_time_stop + 4) = (uint32_t)(stop_time >> 32);

        if (stop_out)
            *(uint32_t *)(uintptr_t)stop_out = 1;

        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            mesh_log_fn log = osi ? (mesh_log_fn)osi[OSI_LOG] : NULL;

            if (log) {
                uint32_t stamp = ((osi_u32_fn)osi[OSI_LOG_TIMESTAMP])();
                uint32_t state = *(const mesh_word *)(g_mesh_ext_vote_state + 20);
                uint32_t scan_times = s_vote_scan_times;
                const char *reason = state == 2 ? "by children, " :
                                     state == 1 ? "by root, " : "unknown";
                uint32_t time_lo = *(const mesh_word *)(vote_log_time_stop + 0);
                uint32_t time_hi = *(const mesh_word *)(vote_log_time_stop + 4);
                int64_t time = (int64_t)(int32_t)time_hi * INT64_C(4294967296)
                             + time_lo;

                log(3, mesh_tag,
                    "I (%d) %s: [VOTE:%d][%d]%sself"
                    "[%02x:%02x:%02x:%02x:%02x:%02x,%d]"
                    "[found root, stop vote]<from scan>[time:%lldms]%s\n",
                    stamp, mesh_tag, scan_times, state, reason,
                    g_mesh_self_sta_addr[0], g_mesh_self_sta_addr[1],
                    g_mesh_self_sta_addr[2], g_mesh_self_sta_addr[3],
                    g_mesh_self_sta_addr[4], g_mesh_self_sta_addr[5],
                    (int)(int8_t)g_mesh_ie[29], (long long)(time >> 10),
                    (g_mesh_ext_vote_state[0] & 4u) ? "[STOP]" : "");
            }
        }
    }

    unsigned count = (unsigned)s_parent_idle_list[4] + s_parent_map_list[4];
    unsigned previous = (unsigned)g_mesh_ie[26] | ((unsigned)g_mesh_ie[27] << 8);

    if (count != previous) {
        g_mesh_ie[26] = (uint8_t)count;
        g_mesh_ie[27] = (uint8_t)(count >> 8);
        esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
    }

    return 0;
}
