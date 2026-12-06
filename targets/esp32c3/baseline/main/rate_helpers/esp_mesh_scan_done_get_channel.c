/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern uint32_t g_mesh_topology;
extern uint32_t g_mesh_rt_capacity;
extern uint32_t mesh_w50_scan_times_3;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_ie[58];
extern void **g_osi_funcs_p;

extern void *mesh_malloc(size_t, const char *, unsigned);
extern void mesh_free(void *, const char *, unsigned);
extern void esp_mesh_flush_scan_result(void);
extern int esp_wifi_scan_get_cur_ap_info(uint32_t, int32_t *);
extern int esp_wifi_scan_get_cur_ap_record(uint32_t, void *, void *);
extern int esp_mesh_is_same_router(const void *);
extern int esp_mesh_is_root_conflicts_allowed(void);
extern int esp_wifi_vnd_mesh_set(const void *, unsigned);

/* Keep these as calls to the archive's external symbols. */
extern size_t scan_strnlen(const char *, size_t) __asm__("strnlen");
extern void *scan_memset(void *, int, size_t) __asm__("memset");
extern int scan_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *scan_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_get_word_fn)(void);

enum {
    OSI_FREE_HEAP = 46,
    OSI_LOG_WRITE = 83,
    OSI_LOG_TIMESTAMP = 85
};

struct scan_ap_record {
    uint8_t data[96];
    uint32_t router_ie_addr;
    uint8_t tail[8];
};

static const char scan_function[] = "esp_mesh_scan_done_get_channel";
static const char scan_file[] = "mesh_network.c";
static const char mesh_tag[] = "mesh";
static const char ssid_label[] = "S";
static const char encrypted[] = "encrypted";
static const char open_network[] = "open";

static mesh_log_fn get_log_writer(void **osi)
{
    return osi ? (mesh_log_fn)osi[OSI_LOG_WRITE] : (mesh_log_fn)0;
}

static uint32_t log_timestamp(void **osi)
{
    return ((mesh_get_word_fn)osi[OSI_LOG_TIMESTAMP])();
}

static unsigned read_le16(const uint8_t *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

static uint32_t read_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

uint32_t esp_mesh_scan_done_get_channel(uint32_t scan_arg,
                                       uint32_t channel_arg,
                                       uint32_t router_found_arg,
                                       uint32_t scan_router)
{
    uint8_t *channel = (uint8_t *)(uintptr_t)channel_arg;
    uint8_t *router_found = (uint8_t *)(uintptr_t)router_found_arg;
    const uint8_t *scan = (const uint8_t *)(uintptr_t)scan_arg;
    void **osi;
    mesh_log_fn log;

    if (!channel || !router_found) {
        if (g_log_level > 2) {
            osi = g_osi_funcs_p;
            log = get_log_writer(osi);
            if (log) {
                uint32_t ts = log_timestamp(osi);
                log(3, mesh_tag, "I (%d) %s: %s %u null args\n",
                    ts, mesh_tag, scan_file, channel ? 65u : 64u);
            }
        }
        return 0x4008u;
    }

    uint32_t topology = g_mesh_topology;
    uint32_t scan_flags = topology ? 24u : 9u;
    size_t mesh_ie_size = topology ? 62u : 58u;
    size_t alloc_size = mesh_ie_size + 13u;
    uint8_t best_bssid[6] = {0};
    int need_encryption =
        scan_strnlen((const char *)g_mesh_ext_cfg + 51, 64) != 0;
    uint8_t *ie = mesh_malloc(alloc_size, scan_function, 85);

    if (!ie) {
        osi = g_osi_funcs_p;
        log = get_log_writer(osi);
        if (log) {
            uint32_t ts = log_timestamp(osi);
            uint32_t heap =
                ((mesh_get_word_fn)g_osi_funcs_p[OSI_FREE_HEAP])();
            log(1, mesh_tag,
                "E (%d) %s: [%s,%d] malloc ie_len(size:%d)fail, heap:%d\n",
                ts, mesh_tag, scan_file, 87, (int)alloc_size, heap);
        }
        esp_mesh_flush_scan_result();
        return 0;
    }

    ++mesh_w50_scan_times_3;

    uint32_t ap_count = 0, other_id = 0, idle_count = 0;
    uint32_t candidate_count = 0, root_count = 0;
    uint16_t matching_count = 0;
    int root_capacity = 0, candidate_capacity = 0;
    unsigned root_channel = 0, candidate_channel = 0, router_channel = 0;
    int best_rssi = -120;

    for (;;) {
        int32_t ie_len = 0;
        struct scan_ap_record record;
        uint8_t *ap = record.data;

        if (esp_wifi_scan_get_cur_ap_info(scan_flags, &ie_len) != 0)
            break;

        scan_memset(&record, 0, sizeof(record));
        if (ie_len > 0) {
            scan_memset(ie, 0, alloc_size);
            if (ie_len == (int32_t)alloc_size)
                record.router_ie_addr = (uint32_t)(uintptr_t)(ie + mesh_ie_size);
        }

        if (esp_wifi_scan_get_cur_ap_record(scan_flags, &record, ie) != 0) {
            osi = g_osi_funcs_p;
            log = get_log_writer(osi);
            if (log) {
                uint32_t ts = log_timestamp(osi);
                log(1, mesh_tag, "E (%d) %s: [%s,%d] pandora\n\n",
                    ts, mesh_tag, scan_file, 115);
            }
        }

        ++ap_count;
        if (ie_len != 0) {
            if (scan_memcmp(ie + 8, g_mesh_ie + 8, 6) != 0) {
                ++other_id;
                continue;
            }

            ++matching_count;
            int capacity = (int)read_le16(ie + 20);
            int32_t limit = (int32_t)g_mesh_rt_capacity;
            unsigned type = ie[7];

            if (type == 1) {
                ++root_count;
                if (g_log_level > 2) {
                    osi = g_osi_funcs_p;
                    log = get_log_writer(osi);
                    if (log) {
                        uint32_t ts = log_timestamp(osi);
                        log(3, mesh_tag,
                            "I (%d) %s: find root:%s, root_cap:%d(max:%d), "
                            "new channel:%d, old channel:%d\n",
                            ts, mesh_tag, (const char *)ap + 6,
                            (int)read_le16(ie + 20), limit,
                            (int)ap[39], (int)root_channel);
                    }
                }

                int current_capacity = (int)read_le16(ie + 20);
                if (capacity < limit &&
                    (root_capacity == 0 || current_capacity < root_capacity))
                    root_channel = ap[39];
                root_capacity = current_capacity;

                if (!(g_mesh_ext_cfg[196] & 2u) &&
                    esp_mesh_is_same_router(
                        (const void *)(uintptr_t)record.router_ie_addr) == 1 &&
                    !esp_mesh_is_root_conflicts_allowed() && root_count != 1) {
                    g_mesh_ie[30] |= 32u;
                    esp_wifi_vnd_mesh_set(g_mesh_ie, 0);
                }
            } else if (type == 0) {
                ++idle_count;
            } else if (type != 3 && !(ie[30] & 8u)) {
                ++candidate_count;
                if (capacity < limit &&
                    (candidate_capacity == 0 || capacity < candidate_capacity))
                    candidate_channel = ap[39];
                candidate_capacity = capacity;
            }
            continue;
        }

        if ((g_mesh_ext_cfg[196] & 2u) ||
            scan_memcmp(g_mesh_ext_cfg + 12, ap + 6, 32) != 0)
            continue;

        if (g_log_level > 2) {
            osi = g_osi_funcs_p;
            log = get_log_writer(osi);
            if (log) {
                uint32_t ts = log_timestamp(osi);
                log(3, mesh_tag,
                    "I (%d) %s: [%s%d]%s, %02x:%02x:%02x:%02x:%02x:%02x, "
                    "channel:%d, rssi:%d\n",
                    ts, mesh_tag, ssid_label, ap_count, (const char *)ap + 6,
                    ap[0], ap[1], ap[2], ap[3], ap[4], ap[5],
                    ap[39], (int)(int8_t)ap[44]);
            }
        }

        if (g_mesh_ext_cfg[196] & 1u) {
            if (scan_memcmp(ap, g_mesh_ext_cfg + 190, 6) != 0)
                continue;
        } else if (scan_memcmp(g_mesh_ext_cfg + 12, ap + 6, 32) != 0) {
            continue;
        }

        if (g_log_level > 2) {
            osi = g_osi_funcs_p;
            log = get_log_writer(osi);
            if (log) {
                uint32_t ts = log_timestamp(osi);
                log(3, mesh_tag,
                    "I (%d) %s: find router:[ssid_len:%d]%s, rssi:%d, "
                    "%02x:%02x:%02x:%02x:%02x:%02x(%s), "
                    "new channel:%d, old channel:%d\n",
                    ts, mesh_tag, g_mesh_ext_cfg[44],
                    (const char *)g_mesh_ext_cfg + 12, (int)(int8_t)ap[44],
                    ap[0], ap[1], ap[2], ap[3], ap[4], ap[5],
                    read_le32(ap + 48) ? encrypted : open_network,
                    ap[39], (int)router_channel);
            }
        }

        if ((read_le32(ap + 48) != 0) != need_encryption) {
            if (g_log_level > 2) {
                osi = g_osi_funcs_p;
                log = get_log_writer(osi);
                if (log) {
                    uint32_t ts = log_timestamp(osi);
                    log(3, mesh_tag,
                        "I (%d) %s: [%s%d]ignore %s, channel:%d due to "
                        "different auth mode(%d) from mine(%s)\n",
                        ts, mesh_tag, ssid_label, ap_count,
                        (const char *)ap + 6, ap[39], read_le32(ap + 48),
                        need_encryption ? encrypted : open_network);
                }
            }
            continue;
        }

        int rssi = (int)(int8_t)ap[44];
        if (rssi > best_rssi) {
            best_rssi = rssi;
            router_channel = ap[39];
            best_bssid[0] = ap[0];
            best_bssid[1] = ap[1];
            best_bssid[2] = ap[2];
            best_bssid[3] = ap[3];
            best_bssid[4] = ap[4];
            best_bssid[5] = ap[5];
        }
    }

    mesh_free(ie, scan_function, 231);

    if (router_channel) {
        *router_found = 1;
        if (!(g_mesh_ext_cfg[196] & 1u)) {
            g_mesh_ext_cfg[196] |= 1u;
            scan_memcpy(g_mesh_ext_cfg + 190, best_bssid, 6);
        }
    }

    *channel = (uint8_t)(root_channel ? root_channel :
                         candidate_channel ? candidate_channel : router_channel);

    if (g_log_level > 2) {
        osi = g_osi_funcs_p;
        log = get_log_writer(osi);
        if (log) {
            uint32_t ts = log_timestamp(osi);
            unsigned flags = g_mesh_ie[30];
            log(3, mesh_tag,
                "I (%d) %s: [FIND][ch:%d]AP:%d, otherID:%d, MAP:%d, "
                "idle:%d, candidate:%d, root:%d"
                "[%02x:%02x:%02x:%02x:%02x:%02x]%s%s%s%s\n",
                ts, mesh_tag, scan[1], ap_count, other_id, matching_count,
                idle_count, candidate_count, root_count,
                g_mesh_ext_cfg[190], g_mesh_ext_cfg[191], g_mesh_ext_cfg[192],
                g_mesh_ext_cfg[193], g_mesh_ext_cfg[194], g_mesh_ext_cfg[195],
                router_channel ? "router found" : "",
                (flags & 2u) ? "[VOTING]" : "",
                (flags & 64u) ? "[FIXED-ROOT]" : "",
                scan_router ? "<scan router>" : "");
            if (g_log_level <= 2)
                goto done;
        }

        osi = g_osi_funcs_p;
        log = get_log_writer(osi);
        if (log) {
            uint32_t ts = log_timestamp(osi);
            unsigned selected = *channel;
            log(3, mesh_tag,
                "I (%d) %s: [FIND:%d]%sfind a network, channel:%d, "
                "cfg<channel:%d, router:%s, %02x:%02x:%02x:%02x:%02x:%02x>\n\n",
                ts, mesh_tag, mesh_w50_scan_times_3, selected ? "" : "fail to ",
                (int)selected, g_mesh_ext_cfg[4], (const char *)g_mesh_ext_cfg + 12,
                g_mesh_ext_cfg[45], g_mesh_ext_cfg[46], g_mesh_ext_cfg[47],
                g_mesh_ext_cfg[48], g_mesh_ext_cfg[49], g_mesh_ext_cfg[50]);
        }
    }

done:
    if (*channel)
        mesh_w50_scan_times_3 = 0;
    return 0;
}
