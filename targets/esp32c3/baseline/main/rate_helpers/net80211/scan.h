/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Scan state owned by ieee80211_scan.o: gScanStruct (.bss, 0x11c bytes),
 * published through the g_scan pointer by net80211_data_ptr_init() and
 * stored in the IC by ieee80211_scan_attach(), plus the default scan
 * parameters in app_scan_params.
 *
 * Offsets come from the retail RV32 code (tools/structmap.py --only
 * g_scan app_scan_params) and the reconstructed callers, and are pinned by
 * the static assertions below. The evidence for each name is noted next to
 * it; unknown ranges stay reserved_<offset>.
 */
#ifndef NET80211_SCAN_H
#define NET80211_SCAN_H

#include <stddef.h>
#include <stdint.h>

#include "regdomain.h"

/*
 * Bits of net80211_scan.type, the first scan_start() argument, logged as
 * "start scan: type=0x%x". cnx_sta_scan_cmd() derives them from
 * wifi_scan_config_t.
 */
#define NET80211_SCAN_T_PASSIVE      0x00004000u /* scan_type == WIFI_SCAN_TYPE_PASSIVE; scan_op_start() logs "passive scan, listen only" */
#define NET80211_SCAN_T_DES_CHAN     0x00008000u /* wifi_scan_config_t.channel accepted by chm_check_channel_is_valid(); only des_chan is scanned */
#define NET80211_SCAN_T_CHAN_BITMAP  0x00040000u /* channel list built by scan_bitmap_to_channel_list() from wifi_scan_config_t.channel_bitmap */

/* Common type/priority pair for an application-requested scan. */
#define NET80211_SCAN_USER_FLAGS       0x0000010fu
#define NET80211_SCAN_PRIORITY_USER    3u

/* Bits of net80211_scan.ss_state, logged as "ss_state=0x%x". */
#define NET80211_SCAN_SS_RUNNING     0x01u /* set by scan_start(); scan_start_handler() logs "scan is already cancelled" when clear */
#define NET80211_SCAN_SS_ON_CHANNEL  0x02u /* set by scan_op_start() when the channel operation starts, cleared by scan_op_end() */
#define NET80211_SCAN_SS_MATCHED     0x04u /* set by scan_parse_beacon() ("bssid equal", "profile match"); scan_op_end() logs "find first mathched ssid, scan done" */
#define NET80211_SCAN_SS_CHAN_PENDING 0x08u /* set by scan_next_channel() before chm_start_op() ("perform scan"), cleared by scan_op_start() */

/* net80211_scan.probe_ssid_mode[] values, as scan_send_probe() uses them. */
#define NET80211_SCAN_PROBE_NONE     0u
#define NET80211_SCAN_PROBE_SPECIFIC 1u /* "scan specific ssid=%s" */
#define NET80211_SCAN_PROBE_ANY      2u /* "scan any ssid" (wildcard SSID) */

#define NET80211_SCAN_PROBE_SSIDS    2  /* scan_send_probe() stops once probe_index > 1; callers use slots 0 and 1 */
#define NET80211_SCAN_HISTORY_SLOTS  3  /* scan_update_scan_history(): "scan histroy table is not full yet" below 3 */

/* wifi_scan_config_t and its nested records (esp_wifi_types_generic.h). */
struct wifi_scan_time {
    struct {
        uint32_t min;
        uint32_t max;
    } active;
    uint32_t passive;
};

struct wifi_scan_channel_bitmap {
    uint16_t ghz_2_channels;
    uint16_t reserved_2;
    uint32_t ghz_5_channels;
};

struct wifi_scan_config {
    uint8_t *ssid;                   /* +0: optional NUL-terminated SSID */
    uint8_t *bssid;                  /* +4: optional six-byte BSSID */
    uint8_t channel;                 /* +8: zero means all channels */
    uint8_t show_hidden;             /* +9: bool */
    uint8_t reserved_0a[2];
    uint32_t scan_type;              /* +0xc: wifi_scan_type_t */
    struct wifi_scan_time scan_time; /* +0x10 */
    uint8_t home_chan_dwell_time;    /* +0x1c */
    uint8_t reserved_1d[3];
    struct wifi_scan_channel_bitmap channel_bitmap; /* +0x20 */
    uint8_t coex_background_scan;    /* +0x28: bool */
    uint8_t max_scan_ap_num;         /* +0x29 */
    uint8_t reserved_2a[2];
};

#define WIFI_SCAN_TYPE_ACTIVE  0u
#define WIFI_SCAN_TYPE_PASSIVE 1u

#define WIFI_ACTIVE_SCAN_MIN_DEFAULT_TIME 0u
#define WIFI_ACTIVE_SCAN_MAX_DEFAULT_TIME 120u
#define WIFI_PASSIVE_SCAN_DEFAULT_TIME    360u

_Static_assert(offsetof(struct wifi_scan_config, channel) == 8,
               "scan config channel");
_Static_assert(offsetof(struct wifi_scan_config, scan_type) == 12,
               "scan config type");
_Static_assert(offsetof(struct wifi_scan_config, scan_time) == 16,
               "scan config times");
_Static_assert(offsetof(struct wifi_scan_config, home_chan_dwell_time) == 28,
               "scan config home dwell");
_Static_assert(offsetof(struct wifi_scan_config, channel_bitmap) == 32,
               "scan config channel bitmap");
_Static_assert(offsetof(struct wifi_scan_config, coex_background_scan) == 40,
               "scan config coexistence mode");
_Static_assert(sizeof(struct wifi_scan_config) == 44,
               "wifi_scan_config_t size");

/* An SSID sent in directed probe requests (scan_add_probe_ssid()). */
struct net80211_scan_probe_ssid {
    uint32_t len;                    /* +0x0: SSID length, 0..32 */
    uint8_t ssid[32];                /* +0x4: cleared to 32 bytes, then len bytes copied */
};

/*
 * A remembered SSID and the channel it was found on, logged by
 * scan_prefer_chan() as "history=%d, ssid=%s, channel=%d".
 */
struct net80211_scan_history {
    char ssid[33];                   /* +0x00: NUL-terminated, at most 31 characters */
    uint8_t age;                     /* +0x21: incremented on every update, reset when the entry is refreshed; the oldest entry is replaced */
    uint8_t channel;                 /* +0x22: scan_prefer_chan() returns it for a matching SSID */
    uint8_t reserved_23;             /* +0x23: fourth scan_update_scan_history() argument */
};

struct net80211_scan {
    uint32_t type;                   /* +0x000: NET80211_SCAN_T_*; scan_start() arg0, returned by scan_get_type() */
    uint8_t inter_chan_timer[20];    /* +0x004: ETSTimer with scan_inter_channel_timeout (ieee80211_scan_attach) */
    uint8_t oper_chan_timer[20];     /* +0x018: ETSTimer with scan_enter_oper_channel (ieee80211_scan_attach) */
    uint32_t reserved_02c;           /* +0x02c: inter_chan_timer re-arm period when type bit 0x200 is set */
    uint32_t active_max;             /* +0x030: ms; "act_dur=<min,max>"; copied from app_scan_params scan_time.active.max */
    uint32_t active_min;             /* +0x034: ms; copied from scan_time.active.min */
    uint32_t passive;                /* +0x038: ms; "pas_dur=%d"; copied from scan_time.passive */
    void (*done_cb)(uint32_t arg, uint32_t status); /* +0x03c: scan_start() arg2, "cb=%p"; called by scan_done() */
    void *done_arg;                  /* +0x040: scan_start() arg3, "arg=%p" */
    uint8_t priority;                /* +0x044: chm_acquire_lock() priority, "priority=%d" */
    uint8_t chan_index;              /* +0x045: next chan_list index, "index=%d" */
    uint8_t ss_state;                /* +0x046: NET80211_SCAN_SS_*, "ss_state=0x%x" */
    uint8_t just_scan;               /* +0x047: "cancel previous scan, ss_state=0x%x, just_scan=%d"; set by cnx_sta_scan_cmd() */
    uint8_t nchans;                  /* +0x048: entries in chan_list, "nchans=%d" */
    uint8_t reserved_049[3];
    uint8_t *chan_list;              /* +0x04c: g_scan_chan_list (ieee80211_scan_attach) */
    struct net80211_scan_probe_ssid probe_ssid[NET80211_SCAN_PROBE_SSIDS]; /* +0x050 */
    uint8_t probe_ssid_mode[NET80211_SCAN_PROBE_SSIDS]; /* +0x098: NET80211_SCAN_PROBE_* per probe_ssid slot */
    uint8_t probe_index;             /* +0x09a: probe_ssid slot scan_send_probe() sends next */
    uint8_t des_chan;                /* +0x09b: scan_set_desChan(); logged as "hint=%d" (255 = none) */
    uint8_t bssid[6];                /* +0x09c: scan_add_bssid(); probe-request destination when bssid_set */
    uint8_t bssid_set;               /* +0x0a2: scan_add_bssid() sets, scan_remove_bssid() clears */
    uint8_t show_hidden;             /* +0x0a3: wifi_scan_config_t.show_hidden (cnx_sta_scan_cmd) */
    struct net80211_scan_history history[NET80211_SCAN_HISTORY_SLOTS]; /* +0x0a4 */
    uint8_t history_num;             /* +0x110: used history slots, "history_num=%d" */
    uint8_t reserved_111[3];
    uint32_t scan_id;                /* +0x114: scan_{set,get}_scan_id() under g_wifi_global_lock */
    uint8_t home_chan_dwell_time;    /* +0x118: ms; wifi_scan_config_t.home_chan_dwell_time via scan_set_current_scan_times() */
    uint8_t coex_background_scan;    /* +0x119: wifi_scan_config_t.coex_background_scan (cnx_sta_scan_cmd) */
    uint8_t max_scan_ap_num;         /* +0x11a: wifi_scan_config_t.max_scan_ap_num (cnx_sta_scan_cmd) */
    uint8_t reserved_11b;
};

/*
 * Same layout as ESP-IDF wifi_scan_default_params_t
 * (esp_wifi_types_generic.h); scan_reset_default_app_params() logs it as
 * "min,max,passive,chan_dwell,max_offchan".
 */
struct net80211_scan_default_params {
    uint32_t active_min;             /* +0x0: scan_time.active.min */
    uint32_t active_max;             /* +0x4: scan_time.active.max */
    uint32_t passive;                /* +0x8: scan_time.passive */
    uint8_t home_chan_dwell_time;    /* +0xc */
    uint8_t reserved_0d;
    uint16_t max_offchan_duration_ms; /* +0xe */
};

_Static_assert(sizeof(struct net80211_scan_probe_ssid) == 36, "probe SSID slot is 36 bytes");
_Static_assert(sizeof(struct net80211_scan_history) == 36, "history slot is 36 bytes");
_Static_assert(offsetof(struct net80211_scan_history, age) == 0x21, "age");
_Static_assert(offsetof(struct net80211_scan_history, channel) == 0x22, "channel");
_Static_assert(offsetof(struct net80211_scan, inter_chan_timer) == 0x004, "inter_chan_timer");
_Static_assert(offsetof(struct net80211_scan, oper_chan_timer) == 0x018, "oper_chan_timer");
_Static_assert(offsetof(struct net80211_scan, active_max) == 0x030, "active_max");
_Static_assert(offsetof(struct net80211_scan, active_min) == 0x034, "active_min");
_Static_assert(offsetof(struct net80211_scan, passive) == 0x038, "passive");
_Static_assert(offsetof(struct net80211_scan, done_cb) == 0x03c, "done_cb");
_Static_assert(offsetof(struct net80211_scan, done_arg) == 0x040, "done_arg");
_Static_assert(offsetof(struct net80211_scan, priority) == 0x044, "priority");
_Static_assert(offsetof(struct net80211_scan, chan_index) == 0x045, "chan_index");
_Static_assert(offsetof(struct net80211_scan, ss_state) == 0x046, "ss_state");
_Static_assert(offsetof(struct net80211_scan, just_scan) == 0x047, "just_scan");
_Static_assert(offsetof(struct net80211_scan, nchans) == 0x048, "nchans");
_Static_assert(offsetof(struct net80211_scan, chan_list) == 0x04c, "chan_list");
_Static_assert(offsetof(struct net80211_scan, probe_ssid) == 0x050, "probe_ssid");
_Static_assert(offsetof(struct net80211_scan, probe_ssid_mode) == 0x098, "probe_ssid_mode");
_Static_assert(offsetof(struct net80211_scan, probe_index) == 0x09a, "probe_index");
_Static_assert(offsetof(struct net80211_scan, des_chan) == 0x09b, "des_chan");
_Static_assert(offsetof(struct net80211_scan, bssid) == 0x09c, "bssid");
_Static_assert(offsetof(struct net80211_scan, bssid_set) == 0x0a2, "bssid_set");
_Static_assert(offsetof(struct net80211_scan, show_hidden) == 0x0a3, "show_hidden");
_Static_assert(offsetof(struct net80211_scan, history) == 0x0a4, "history");
_Static_assert(offsetof(struct net80211_scan, history_num) == 0x110, "history_num");
_Static_assert(offsetof(struct net80211_scan, scan_id) == 0x114, "scan_id");
_Static_assert(offsetof(struct net80211_scan, home_chan_dwell_time) == 0x118, "home_chan_dwell_time");
_Static_assert(offsetof(struct net80211_scan, coex_background_scan) == 0x119, "coex_background_scan");
_Static_assert(offsetof(struct net80211_scan, max_scan_ap_num) == 0x11a, "max_scan_ap_num");
_Static_assert(sizeof(struct net80211_scan) == 0x11c, "retail .bss.gScanStruct size");
_Static_assert(offsetof(struct net80211_scan_default_params, home_chan_dwell_time) == 0xc, "home_chan_dwell_time");
_Static_assert(offsetof(struct net80211_scan_default_params, max_offchan_duration_ms) == 0xe, "max_offchan_duration_ms");
_Static_assert(sizeof(struct net80211_scan_default_params) == 0x10, "retail .bss.app_scan_params size");

extern struct net80211_scan gScanStruct;
extern struct net80211_scan *g_scan;
extern struct net80211_scan_default_params app_scan_params;

/*
 * One scan result in the g_ic.scan_ap_list queue (96 bytes, _wifi_zalloc'd by
 * scan_add_ssid() and filled by scan_add_ssid_do(); scan_parse_beacon() also
 * fills the scratch copy at g_ic+0xd0). The queue is sorted by descending
 * rssi and is protected by g_wifi_global_lock. The same offsets are used by
 * targets/esp32c3/baseline/main/scan_queue_abi.h (QUEUE_HEAD_OFFSET, ENTRY_BSSID_OFFSET,
 * BSS_NODE_SIZE) and the pilot scan_population.c.
 */
struct net80211_scan_bss {
    struct net80211_scan_bss *next;  /* +0x00: queue link, NULL at the tail */
    uint8_t bssid[6];                /* +0x04: transmitter address of the beacon (frame + 10) */
    uint8_t ssid[32];                /* +0x0a: cleared, then strncpy'd (not NUL-terminated at 32) */
    uint8_t ssid_len;                /* +0x2a: 0 for a hidden SSID */
    uint8_t primary;                 /* +0x2b: DS channel from the parsed record */
    uint8_t second;                  /* +0x2c: HT secondary channel: 0 none, 1 above, 2 below */
    int8_t rssi;                     /* +0x2d: sort key */
    uint8_t authmode;                /* +0x2e: wifi_auth_mode_t; 17 until classified */
    uint8_t hidden;                  /* +0x2f: scan_check_hidden() of the SSID element */
    uint16_t rx_info;                /* +0x30: RX descriptor halfword +24 */
    uint16_t parsed_114;             /* +0x32: halfword +114 of the parsed record */
    uint8_t *mesh_ie;                /* +0x34: 62-byte copy of the mesh element (parsed +84) */
    uint8_t *mesh_assoc_ie;          /* +0x38: 13-byte copy of parsed +104 */
    uint8_t parsed_112;              /* +0x3c: byte +112 of the parsed record */
    uint8_t reserved_3d[3];
    uint32_t pairwise_cipher;        /* +0x40: from the last WPA/RSN/override element parsed */
    uint32_t group_cipher;           /* +0x44 */
    uint8_t wps;                     /* +0x48: a WPS element is present */
    uint8_t reserved_49[3];
    uint32_t phy_mode;               /* +0x4c: 1 = 11b, 2 = 11g, 4 = 11n, 8 = LR only */
    uint8_t reserved_50[0x5c - 0x50];
    uint8_t rx_flag;                 /* +0x5c: bit 31 of RX control word 7 */
    uint8_t ftm_responder;           /* +0x5d: Extended Capabilities bit 70 */
    uint8_t owe_channel;             /* +0x5e: from the OWE transition element */
    uint8_t owe_opclass;             /* +0x5f */
};

/*
 * Public wifi_ap_record_t (esp_wifi_types_generic.h). Scan-result consumers
 * copy the compact net80211_scan_bss fields into this record; the connected-
 * AP query fills the same layout from a net80211_node.
 */
struct wifi_ap_record {
    uint8_t bssid[6];
    uint8_t ssid[33];
    uint8_t primary;
    uint32_t second;                 /* wifi_second_chan_t */
    int8_t rssi;
    uint8_t reserved_45[3];
    uint32_t authmode;               /* wifi_auth_mode_t */
    uint32_t pairwise_cipher;        /* wifi_cipher_type_t */
    uint32_t group_cipher;
    uint32_t ant;                    /* wifi_ant_t */
    uint32_t phy_flags;              /* WIFI_AP_PHY_* */
    struct wifi_country country;
    uint32_t he_ap;                  /* wifi_he_ap_info_t */
    uint32_t bandwidth;              /* wifi_bandwidth_t */
    uint8_t vht_ch_freq1;
    uint8_t vht_ch_freq2;
    uint8_t reserved_5a[2];
};

#define WIFI_AP_PHY_11B 0x001u
#define WIFI_AP_PHY_11G 0x002u
#define WIFI_AP_PHY_11N 0x004u
#define WIFI_AP_PHY_LR  0x008u
#define WIFI_AP_WPS     0x080u
#define WIFI_AP_FTM_RESPONDER 0x100u

_Static_assert(offsetof(struct net80211_scan_bss, bssid) == 0x04, "scan bss bssid");
_Static_assert(offsetof(struct net80211_scan_bss, ssid) == 0x0a, "scan bss ssid");
_Static_assert(offsetof(struct net80211_scan_bss, ssid_len) == 0x2a, "scan bss ssid_len");
_Static_assert(offsetof(struct net80211_scan_bss, rssi) == 0x2d, "scan bss rssi");
_Static_assert(offsetof(struct net80211_scan_bss, authmode) == 0x2e, "scan bss authmode");
_Static_assert(offsetof(struct net80211_scan_bss, rx_info) == 0x30, "scan bss rx_info");
_Static_assert(offsetof(struct net80211_scan_bss, mesh_ie) == 0x34, "scan bss mesh_ie");
_Static_assert(offsetof(struct net80211_scan_bss, parsed_112) == 0x3c, "scan bss parsed_112");
_Static_assert(offsetof(struct net80211_scan_bss, pairwise_cipher) == 0x40, "scan bss pairwise_cipher");
_Static_assert(offsetof(struct net80211_scan_bss, wps) == 0x48, "scan bss wps");
_Static_assert(offsetof(struct net80211_scan_bss, phy_mode) == 0x4c, "scan bss phy_mode");
_Static_assert(offsetof(struct net80211_scan_bss, rx_flag) == 0x5c, "scan bss rx_flag");
_Static_assert(offsetof(struct net80211_scan_bss, owe_opclass) == 0x5f, "scan bss owe_opclass");
_Static_assert(sizeof(struct net80211_scan_bss) == 96, "scan_add_ssid() allocates 96 bytes");
_Static_assert(offsetof(struct wifi_ap_record, primary) == 39, "AP record primary");
_Static_assert(offsetof(struct wifi_ap_record, rssi) == 44, "AP record rssi");
_Static_assert(offsetof(struct wifi_ap_record, authmode) == 48, "AP record authmode");
_Static_assert(offsetof(struct wifi_ap_record, ant) == 60, "AP record ant");
_Static_assert(offsetof(struct wifi_ap_record, phy_flags) == 64, "AP record phy_flags");
_Static_assert(offsetof(struct wifi_ap_record, country) == 68, "AP record country");
_Static_assert(offsetof(struct wifi_ap_record, bandwidth) == 84, "AP record bandwidth");
_Static_assert(sizeof(struct wifi_ap_record) == 92, "wifi_ap_record_t size");

extern uint16_t scannum;             /* entries in g_ic.scan_ap_list */

#endif
