/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_ie[58];
extern void *g_mesh_chain;
extern uint8_t g_is_wifi_connected;
extern uint8_t g_is_root_fixed;
extern uint8_t g_is_standalone_sta;
extern uint8_t g_mesh_ext_vote_state[28];
extern uint8_t g_mesh_self_sta_addr[6];
extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t s_mesh_print_scan_result_enable;
extern uint8_t s_vote_expire_list[8];
extern uint8_t s_parent_map_list[8];
extern uint8_t s_parent_root_children_list[8];
extern uint8_t s_parent_cyclic_list[8];
extern uint8_t s_parent_idle_list[8];
extern uint32_t s_vote_ps_times;
extern uint16_t s_mesh_last_layer;

extern void *mesh_malloc(size_t, const char *, unsigned);
extern void mesh_free(void *, const char *, unsigned);
extern void esp_mesh_flush_scan_result(void);
extern void esp_mesh_ie_update_rssi(void);
extern void esp_wifi_scan_sort_ap_records(void);
extern int esp_wifi_scan_sort_get_cur_ap_info(unsigned, int32_t *);
extern int esp_wifi_scan_sort_get_cur_ap_record(unsigned, void *, uint8_t *);
extern void esp_mesh_ap_list_clear_expire(void *, void *);
extern int esp_mesh_is_same_router(const void *);
extern void mesh_scan_done_process_weak(void *);
extern void scan_result_print(unsigned, void *, unsigned, unsigned, void *);
extern void mesh_parent_insert_candidate(void *, unsigned, void *);
extern void esp_wifi_vnd_mesh_set(uint8_t *, void **);
extern unsigned is_mesh_child(void *);
extern void *esp_mesh_ap_list_find(void *, void *, unsigned);
extern void esp_mesh_ap_enqueue(void *, void *);

typedef void (*osi_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*osi_value_fn)(void);

struct scan_record {
    uint8_t bytes[92];
    uint8_t *mesh_ie;
    uint8_t *router_ie;
    uint8_t extra[8];
};

struct router_record {
    struct scan_record ap;
    uint8_t found;
};

_Static_assert(offsetof(struct scan_record, mesh_ie) == 92, "RV32 record layout");
_Static_assert(offsetof(struct scan_record, router_ie) == 96, "RV32 record layout");
_Static_assert(offsetof(struct scan_record, extra) == 100, "RV32 record layout");
_Static_assert(sizeof(struct scan_record) == 108, "RV32 record size");
_Static_assert(offsetof(struct router_record, found) == 108, "RV32 router flag");
_Static_assert(sizeof(struct router_record) == 112, "RV32 router record size");

static const char scan_name[] = "esp_mesh_scan_done";
static const char mesh_tag[] = "mesh";
static const char parent_file[] = "mesh_parent.c";

static unsigned read_le16(const uint8_t *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

uint32_t esp_mesh_scan_done(uint32_t request, uint32_t result)
{
    const uint8_t *req = (const uint8_t *)(uintptr_t)request;
    uint8_t *out = (uint8_t *)(uintptr_t)result;
    struct router_record router;
    struct scan_record ap;
    unsigned filter;
    size_t ie_len, alloc_len;
    uint8_t *ie;
    unsigned total = 0, printed = 0;
    unsigned other_id = 0, other_router = 0, roots = 0, candidates = 0;
    uint16_t matched = 0;
    void **osi;
    osi_log_fn log;

    if (!out || !req) {
        if (g_log_level > 2 && (osi = g_osi_funcs_p) != NULL &&
            (log = (osi_log_fn)osi[83]) != NULL) {
            uint32_t now = ((osi_value_fn)osi[85])();
            log(3, mesh_tag, "I (%d) %s: %s %u null args\n",
                now, mesh_tag, parent_file, !out ? 0x175au : 0x175bu);
        }
        return 0x4008;
    }

    filter = g_mesh_topology ? 24u : 9u;
    memset(&router, 0, sizeof(router));
    ie_len = filter == 9u ? 58u : 62u;
    alloc_len = ie_len + 13u;
    ie = mesh_malloc(alloc_len, scan_name, 0x176a);
    if (!ie) {
        osi = g_osi_funcs_p;
        if (osi && (log = (osi_log_fn)osi[83]) != NULL) {
            uint32_t now = ((osi_value_fn)osi[85])();
            uint32_t heap = ((osi_value_fn)g_osi_funcs_p[46])();
            log(1, mesh_tag,
                "E (%d) %s: [%s,%d] malloc ie_len(size:%d)fail, heap:%d\n",
                now, mesh_tag, parent_file, 0x176c, alloc_len, heap);
        }
        esp_mesh_flush_scan_result();
        return 0;
    }

    esp_mesh_ie_update_rssi();
    esp_wifi_scan_sort_ap_records();

    for (;;) {
        int32_t len = 0;
        unsigned field, layer, flags, kind;
        unsigned child = 0;
        void *cyclic = NULL;
        uint8_t bssid_last;

        if (esp_wifi_scan_sort_get_cur_ap_info(filter, &len))
            break;

        memset(&ap, 0, sizeof(ap));
        if (len > 0) {
            memset(ie, 0, alloc_len);
            ap.mesh_ie = ie;
            if (len == (int32_t)alloc_len)
                ap.router_ie = ie + ie_len;
        }

        if (esp_wifi_scan_sort_get_cur_ap_record(filter, &ap, ie)) {
            osi = g_osi_funcs_p;
            if (osi && (log = (osi_log_fn)osi[83]) != NULL) {
                uint32_t now = ((osi_value_fn)osi[85])();
                log(1, mesh_tag, "E (%d) %s: [%s,%d] pandora\n\n",
                    now, mesh_tag, parent_file, 0x1798);
            }
        }

        ++total;
        if (len == 0) {
            if ((g_mesh_ext_cfg[196] & 1) &&
                memcmp(ap.bytes, g_mesh_ext_cfg + 190, 6) == 0) {
                memcpy(&router.ap, &ap, sizeof(ap));
                router.found = 1;
                if (g_mesh_ie[29] != ap.bytes[44]) {
                    g_mesh_ie[29] = ap.bytes[44];
                    esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
                }
            }
            continue;
        }

        esp_mesh_ap_list_clear_expire(s_vote_expire_list, &ap);
        if (g_mesh_topology == 0) {
            layer = ie[15];
            field = ie[14];
        } else {
            memcpy(ap.extra, ie + 58, 4);
            layer = read_le16(ie + 60);
            field = read_le16(ie + 58);
        }

        if (memcmp(ie + 8, g_mesh_ie + 8, 6) != 0) {
            ++other_id;
            continue;
        }

        if (!(g_mesh_ext_cfg[196] & 2) &&
            !esp_mesh_is_same_router(ap.router_ie)) {
            if ((g_is_wifi_connected && req[5]) ||
                (g_mesh_ext_cfg[196] & 2) ||
                (!g_mesh_ext_cfg[115] &&
                 memcmp(g_mesh_ext_cfg + 45, MESH_ZERO_ADDR, 6) != 0)) {
                ++other_router;
                continue;
            }
        }

        ++matched;
        if (g_is_wifi_connected && req[5])
            mesh_scan_done_process_weak(&ap);

        flags = ie[30];
        kind = ie[7];
        if ((flags & 10) == 10) {
            if (kind != 0) {
                if (s_mesh_print_scan_result_enable)
                    scan_result_print(0, &ap, ++printed, 0, NULL);
                mesh_parent_insert_candidate(&ap, 1, s_parent_map_list);
                continue;
            }
        } else if (kind == 1) {
            s_vote_ps_times = 0;
            ++roots;
            if (s_mesh_last_layer == 1) {
                s_mesh_last_layer = 0;
                if (g_mesh_ext_vote_state[0] & 2) {
                    if (!g_is_root_fixed) {
                        g_mesh_ext_vote_state[0] &= (uint8_t)~3u;
                        g_mesh_ie[50] = 0;
                        g_mesh_ie[30] &= (uint8_t)~2u;
                    }
                    esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
                }
            }
        } else if (kind != 0 && kind != 3 && !(flags & 8)) {
            unsigned limit = read_le16(req);
            if (limit == 0 || layer < limit)
                ++candidates;
        }

        if (layer == 2)
            mesh_parent_insert_candidate(&ap, 1, s_parent_root_children_list);

        bssid_last = ap.bytes[5];
        kind = ie[7];
        ap.bytes[5] = (uint8_t)(bssid_last - 1);
        if (kind == 1) {
            ap.bytes[5] = bssid_last;
        } else {
            child = is_mesh_child(&ap);
            ++ap.bytes[5];
            cyclic = esp_mesh_ap_list_find(s_parent_cyclic_list, &ap, 0);
        }

        if (!child && !cyclic && ie[7] != 0 && field != 0) {
            unsigned current = ie[17];
            unsigned maximum = ie[16];

            if (current < maximum ||
                (current == maximum && (ie[30] & 1) &&
                 memcmp(g_mesh_self_sta_addr, ie + 51, 6) == 0)) {
                mesh_parent_insert_candidate(&ap, 1, s_parent_map_list);
            }
        }

        if (ie[7] == 0)
            esp_mesh_ap_enqueue(s_parent_idle_list, &ap);

        if (s_mesh_print_scan_result_enable)
            scan_result_print(0, &ap, ++printed, child, cyclic);
    }

    mesh_free(ie, scan_name, 0x1859);

    out[0] = (roots | candidates) != 0;
    out[1] = router.found;
    if (router.found && !(roots | candidates) &&
        !req[5] && !req[4] && !req[3] && !g_is_standalone_sta) {
        mesh_parent_insert_candidate(&router.ap, 1, s_parent_map_list);
    }

    if (g_log_level > 2 && (osi = g_osi_funcs_p) != NULL &&
        (log = (osi_log_fn)osi[83]) != NULL) {
        uint32_t now = ((osi_value_fn)osi[85])();
        unsigned idle = s_parent_idle_list[4];
        unsigned map = s_parent_map_list[4];
        unsigned last_layer = s_mesh_last_layer;
        unsigned b0 = g_mesh_ext_cfg[190], b1 = g_mesh_ext_cfg[191];
        unsigned b2 = g_mesh_ext_cfg[192], b3 = g_mesh_ext_cfg[193];
        unsigned b4 = g_mesh_ext_cfg[194], b5 = g_mesh_ext_cfg[195];
        const char *found = router.found ? "router found" : "";
        unsigned channel = req[7];
        unsigned limit = read_le16(req);
        unsigned flags = g_mesh_ie[30];
        const char *voting = (flags & 2) ? "[VOTING]" : "";
        const char *fixed = (flags & 64) ? "[FIXED-ROOT]" : "";
        const char *weak = req[5] ? "weak" : "";

        log(3, mesh_tag,
            "I (%d) %s: [SCAN][ch:%d]AP:%d, other(ID:%d, RD:%d), "
            "MAP:%d, idle:%d, candidate:%d, root:%d, topMAP:%d[c:%d,i:%d]"
            "[%02x:%02x:%02x:%02x:%02x:%02x]%s%s%s<%s>\n",
            now, mesh_tag, channel, total, other_id, other_router,
            (unsigned)matched, idle, map, roots, candidates, limit,
            last_layer, b0, b1, b2, b3, b4, b5, found, voting, fixed, weak);
    }

    if (read_le16(g_mesh_ie + 26) != matched) {
        g_mesh_ie[26] = (uint8_t)matched;
        g_mesh_ie[27] = (uint8_t)(matched >> 8);
        esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
    }

    return 0;
}
