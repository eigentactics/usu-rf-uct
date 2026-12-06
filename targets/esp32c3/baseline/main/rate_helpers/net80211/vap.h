/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Layout of a net80211 virtual interface (VAP): the 580-byte block that
 * wifi_create_sta() and wifi_create_softap() allocate with the OSI _zalloc
 * hook and publish as g_ic.sta_vif / g_ic.ap_vif. STA and SoftAP use the
 * same layout; some fields are used by only one role, as noted.
 *
 * Offsets come from the retail RV32 code (tools/structmap.py, which
 * tracks g_ic.0x10 and g_ic.0x14) and are pinned by the static assertions
 * below. Name a field only with evidence and record it next to the field;
 * unknown ranges stay reserved_<offset>.
 *
 * g_ic.sta_vif and g_ic.ap_vif are still declared as byte pointers in
 * ic.h, so use net80211_sta_vap() / net80211_ap_vap() to read them as
 * struct net80211_vap.
 */
#ifndef NET80211_VAP_H
#define NET80211_VAP_H

#include <stddef.h>
#include <stdint.h>
#include "ic.h"

struct net80211_node;

/*
 * Connection state at +0x98. ieee80211_sta_new_state() logs transitions as
 * "state: %s -> %s" with the retail label table "init", "scan", "auth",
 * "assoc", "cac", "run", "csa", "sleep" indexed by this value.
 */
enum net80211_state {
    NET80211_S_INIT = 0,
    NET80211_S_SCAN = 1,
    NET80211_S_AUTH = 2,
    NET80211_S_ASSOC = 3,
    NET80211_S_CAC = 4,
    NET80211_S_RUN = 5,              /* esp_wifi_sta_is_running_internal() */
    NET80211_S_CSA = 6,
    NET80211_S_SLEEP = 7,
};

/* 802.11 authentication method at +0xa8 (FreeBSD ieee80211_authmode values). */
enum net80211_dot11_authmode {
    NET80211_DOT11_AUTH_NONE = 0,
    NET80211_DOT11_AUTH_OPEN = 1,
    NET80211_DOT11_AUTH_SHARED = 2,
    NET80211_DOT11_AUTH_8021X = 3,
    NET80211_DOT11_AUTH_SAE = 6,
};

/* Bits of net80211_vap.started (+0x141). */
#define NET80211_VAP_AP_STARTED  0x01u  /* wifi_softap_start() sets, wifi_softap_stop() clears */
#define NET80211_VAP_STA_STARTED 0x02u  /* wifi_station_start() sets, wifi_station_stop() clears */

/* net80211_vap.connect_status values used by the public scan/connect path. */
#define NET80211_CONNECT_STATUS_CONNECTING 1u
#define NET80211_CONNECT_STATUS_CONNECTED  5u

/* net80211_vap.iface values; ieee80211_send_setup() sends To DS for STA, From DS for SoftAP. */
#define NET80211_IFACE_STA 0u
#define NET80211_IFACE_AP  1u

/* Bits of net80211_vap.flags (+0xa4). */
#define NET80211_VAP_F_PRIVACY   0x10u  /* sta_auth_shared() rejects shared-key authentication without it */
#define NET80211_VAP_F_WME       0x2000u /* WME/QoS enabled for this interface */

/* SoftAP association table: slot 0 is the broadcast node, 1..15 stations. */
#define NET80211_AP_NODE_SLOTS     11   /* +0xec..+0x117: slots 0..10 */
#define NET80211_AP_NODE_EXT_SLOTS 5    /* +0x230..+0x243: slots 11..15 */

struct net80211_vap {
    uint8_t reserved_000[0x4];
    uint8_t mlme_timer[20];          /* +0x4: STA: ETSTimer; ieee80211_sta_new_state() arms it with cnx_auth_timeout ("start %dms AUTH timer") or cnx_assoc_timeout, sta_auth_sae() re-arms it */
    uint8_t beacon_timer[20];        /* +0x18: STA: ETSTimer; cnx_sta_associated() arms it with cnx_beacon_timeout, sta_reset_beacon_timeout() re-arms it for inactive_time seconds */
    uint8_t reserved_02c[0x54 - 0x2c];
    uint8_t assoc_comeback_timer[20]; /* +0x54: STA: ETSTimer; sta_recv_assoc() arms it with sta_assoc_comeback on a temporary association refusal, sta_retry_assoc() disarms it */
    uint8_t reserved_068[0x94 - 0x68];
    uint8_t probe_recovery;          /* +0x94: STA: AP probes sent in beacon-timeout recovery (mgd_probe_send_timeout_process gives up after 4); non-zero makes cnx_beacon_timeout_process() log "Beacon timeout process already ongoing" and off-channel ops log "probe recovery in progress" */
    uint8_t reserved_095[0x98 - 0x95];
    uint32_t state;                  /* +0x98: enum net80211_state */
    uint8_t bssid[6];                /* +0x9c: STA: ieee80211_mlme_connect_bss() copies the BSS address here; the STA_CONNECTED event's bssid */
    uint8_t reserved_0a2[0xa4 - 0xa2];
    uint32_t flags;                  /* +0xa4: NET80211_VAP_F_* */
    uint8_t dot11_authmode;          /* +0xa8: open/shared/802.1X-family authentication method */
    uint8_t reserved_0a9[0xac - 0xa9];
    uint32_t assoc_clock;            /* +0xac: first successful association's WIFI_MAC_CLOCK_REG sample */
    void *challenge;                 /* +0xb0: shared-key challenge text (128 bytes), allocated by ieee80211_alloc_challenge(), freed by sta_auth_shared() at seq 4 */
    uint8_t reserved_0b4[0xe4 - 0xb4];
    struct net80211_node *bss;       /* +0xe4: STA: joined AP; set by ieee80211_mlme_connect_bss(), BSSID read by esp_wifi_get_assoc_bssid_internal() */
    struct net80211_node *bcast_node; /* +0xe8: STA: node made by wifi_create_sta() with address ff:ff:ff:ff:ff:ff */
    struct net80211_node *nodes[NET80211_AP_NODE_SLOTS]; /* +0xec: SoftAP: [0] broadcast node (wifi_create_softap, cnx_node_search for group addresses), [1..10] stations */
    uint32_t node_bitmap;            /* +0x118: SoftAP: bit n set while slot n is used (cnx_node_alloc, cnx_node_remove) */
    uint32_t ps_sta_count;           /* +0x11c: associated stations in power save */
    uint32_t ps_queue_limit;         /* +0x120: aggregate buffered-frame limit */
    uint32_t ps_queued;              /* +0x124: aggregate buffered frames */
    uint32_t ps_tx;                  /* +0x128: frames submitted from PS queues */
    uint32_t ps_dropped;             /* +0x12c: frames rejected or aged out */
    uint8_t last_rx_channel;         /* +0x130: most recent receive channel, recorded by STA/SoftAP input */
    uint8_t reserved_131[0x138 - 0x131];
    uint32_t iface;                  /* +0x138: 0 = STA (wifi_create_sta), 1 = SoftAP (wifi_create_softap) */
    void *hostap_priv;               /* +0x13c: SoftAP: esp_wifi_get_hostap_private_internal() */
    uint8_t connect_status;          /* +0x140: logged as "connect status %d -> %d" */
    uint8_t started;                 /* +0x141: NET80211_VAP_*_STARTED bits */
    uint8_t chan[2];                 /* +0x142: primary, secondary; passed to ieee80211_update_channel(); CSA logs "old=%d" */
    uint32_t flags_ht;               /* +0x144: IEEE80211_FHT_* (net80211/ht.h); set by ieee80211_ht_attach() from wifi_init_config_t */
    uint16_t ampdu_params;           /* +0x148: A-MPDU Parameters field: max length exponent [1:0], min start spacing [4:2] (ieee80211_add_htcap_body) */
    uint8_t reserved_14a[0x14c - 0x14a];
    uint32_t htcaps;                 /* +0x14c: IEEE80211_HTCAP_* | IEEE80211_HTC_* (net80211/ht.h) */
    union {
        uint32_t htext_streams;      /* +0x150: written as one word by ieee80211_ht_attach() */
        struct {
            uint16_t htextcaps;      /* +0x150: HT Extended Capabilities field (ieee80211_add_htcap_body) */
            uint8_t rx_streams;      /* +0x152: spatial streams, sets the Rx MCS bitmask */
            uint8_t tx_streams;      /* +0x153: spatial streams, sets the Tx MCS set field */
        };
    };
    uint8_t phymode;                 /* +0x154: protocol set by ieee80211_set_phy_mode() ("phymode(new:%d, ...)"), copied from NVS at creation */
    uint8_t rate_count;              /* +0x155: entries in rates[]; ieee80211_setup_ratetable() fills both, the beacon/assoc/probe builders read them */
    uint8_t rates[12];               /* +0x156: supported rate codes, at most 12 (11b/g mask 0xfff) */
    uint8_t reserved_162[0x196 - 0x162];
    uint8_t lr_rate_count;           /* +0x196: entries in lr_rates[]; ieee80211_setup_ratetable() sets 2 */
    uint8_t lr_rates[2];             /* +0x197: LR rate codes 32, 33 (ieee80211_setup_ratetable); ieee80211_setup_lr_rates() matches the peer against them */
    uint8_t reserved_199[0x1a0 - 0x199];
    uint32_t rate_mask;              /* +0x1a0: when non-zero, ieee80211_setup_ratetable() ANDs it with the mode's rate mask */
    uint8_t ht_opmode;               /* +0x1a4: SoftAP: HT Operation information byte 2 (HT protection) sent by ieee80211_add_htinfo_body(); hostap_ht_operation_update() logs "current operation mode=0x%X" and sets 3 while non-HT stations or an overlapping BSS are present */
    uint8_t reserved_1a5[0x226 - 0x1a5];
    uint16_t inactive_time;          /* +0x226: esp_wifi_set_inactive_time_local(); from nvs sta/ap ina_time at creation */
    uint8_t max_idle_enable;         /* +0x228: SoftAP: ieee80211_assoc_resp_construct() adds the 5-byte BSS Max Idle element when set; hostap_handle_timer_process() then times stations by their idle period */
    uint8_t max_idle_protected_keepalive; /* +0x229: copied to an associating peer when SoftAP authentication is enabled */
    uint16_t max_idle_period;        /* +0x22a: SoftAP: cap applied to a station's requested idle period in ieee80211_assoc_resp_construct() */
    uint8_t nonht_sta_count;         /* +0x22c: SoftAP: associated stations without HT; hostap_recv_mgmt() counts them, cnx_node_remove() uncounts them */
    uint8_t obss_overlap;            /* +0x22d: SoftAP: set by wifi_softap_set_obss_overlap_process() */
    uint8_t ht40_intolerant_count;   /* +0x22e: associated peers advertising HT 40 MHz Intolerant */
    uint8_t reserved_22f;
    struct net80211_node *nodes_ext[NET80211_AP_NODE_EXT_SLOTS]; /* +0x230: SoftAP: slots 11..15 (cnx_node_search) */
};

_Static_assert(offsetof(struct net80211_vap, mlme_timer) == 0x4, "mlme_timer");
_Static_assert(offsetof(struct net80211_vap, beacon_timer) == 0x18, "beacon_timer");
_Static_assert(offsetof(struct net80211_vap, assoc_comeback_timer) == 0x54, "assoc_comeback_timer");
_Static_assert(offsetof(struct net80211_vap, probe_recovery) == 0x94, "probe_recovery");
_Static_assert(offsetof(struct net80211_vap, state) == 0x98, "state");
_Static_assert(offsetof(struct net80211_vap, bssid) == 0x9c, "bssid");
_Static_assert(offsetof(struct net80211_vap, flags) == 0xa4, "flags");
_Static_assert(offsetof(struct net80211_vap, dot11_authmode) == 0xa8,
               "dot11_authmode");
_Static_assert(offsetof(struct net80211_vap, assoc_clock) == 0xac,
               "assoc_clock");
_Static_assert(offsetof(struct net80211_vap, challenge) == 0xb0, "challenge");
_Static_assert(offsetof(struct net80211_vap, bss) == 0xe4, "bss");
_Static_assert(offsetof(struct net80211_vap, bcast_node) == 0xe8, "bcast_node");
_Static_assert(offsetof(struct net80211_vap, nodes) == 0xec, "nodes");
_Static_assert(offsetof(struct net80211_vap, node_bitmap) == 0x118, "node_bitmap");
_Static_assert(offsetof(struct net80211_vap, ps_sta_count) == 0x11c, "ps_sta_count");
_Static_assert(offsetof(struct net80211_vap, ps_queue_limit) == 0x120, "ps_queue_limit");
_Static_assert(offsetof(struct net80211_vap, ps_queued) == 0x124, "ps_queued");
_Static_assert(offsetof(struct net80211_vap, ps_tx) == 0x128, "ps_tx");
_Static_assert(offsetof(struct net80211_vap, ps_dropped) == 0x12c, "ps_dropped");
_Static_assert(offsetof(struct net80211_vap, last_rx_channel) == 0x130,
               "last_rx_channel");
_Static_assert(offsetof(struct net80211_vap, iface) == 0x138, "iface");
_Static_assert(offsetof(struct net80211_vap, hostap_priv) == 0x13c, "hostap_priv");
_Static_assert(offsetof(struct net80211_vap, connect_status) == 0x140, "connect_status");
_Static_assert(offsetof(struct net80211_vap, started) == 0x141, "started");
_Static_assert(offsetof(struct net80211_vap, chan) == 0x142, "chan");
_Static_assert(offsetof(struct net80211_vap, flags_ht) == 0x144, "flags_ht");
_Static_assert(offsetof(struct net80211_vap, ampdu_params) == 0x148, "ampdu_params");
_Static_assert(offsetof(struct net80211_vap, htcaps) == 0x14c, "htcaps");
_Static_assert(offsetof(struct net80211_vap, htextcaps) == 0x150, "htextcaps");
_Static_assert(offsetof(struct net80211_vap, rx_streams) == 0x152, "rx_streams");
_Static_assert(offsetof(struct net80211_vap, tx_streams) == 0x153, "tx_streams");
_Static_assert(offsetof(struct net80211_vap, phymode) == 0x154, "phymode");
_Static_assert(offsetof(struct net80211_vap, rate_count) == 0x155, "rate_count");
_Static_assert(offsetof(struct net80211_vap, rates) == 0x156, "rates");
_Static_assert(offsetof(struct net80211_vap, lr_rate_count) == 0x196, "lr_rate_count");
_Static_assert(offsetof(struct net80211_vap, lr_rates) == 0x197, "lr_rates");
_Static_assert(offsetof(struct net80211_vap, rate_mask) == 0x1a0, "rate_mask");
_Static_assert(offsetof(struct net80211_vap, inactive_time) == 0x226, "inactive_time");
_Static_assert(offsetof(struct net80211_vap, max_idle_enable) == 0x228, "max_idle_enable");
_Static_assert(offsetof(struct net80211_vap, max_idle_protected_keepalive) ==
                   0x229,
               "max_idle_protected_keepalive");
_Static_assert(offsetof(struct net80211_vap, max_idle_period) == 0x22a, "max_idle_period");
_Static_assert(offsetof(struct net80211_vap, ht_opmode) == 0x1a4, "ht_opmode");
_Static_assert(offsetof(struct net80211_vap, nonht_sta_count) == 0x22c, "nonht_sta_count");
_Static_assert(offsetof(struct net80211_vap, obss_overlap) == 0x22d, "obss_overlap");
_Static_assert(offsetof(struct net80211_vap, ht40_intolerant_count) == 0x22e,
               "ht40_intolerant_count");
_Static_assert(offsetof(struct net80211_vap, nodes_ext) == 0x230, "nodes_ext");
_Static_assert(sizeof(struct net80211_vap) == 580, "wifi_create_sta/softap allocate 580 bytes");

/*
 * Byte offset of SoftAP association slot n (0..15) in the VAP: nodes[] holds
 * slots 0..10, nodes_ext[] slots 11..15. Spelled the way the retail code
 * computes it, (n <= 10 ? 0xec : 0x204) + 4 * n.
 */
#define NET80211_AP_NODE_SLOT_OFFSET(n)                                          \
    (((n) <= NET80211_AP_NODE_SLOTS - 1                                          \
          ? offsetof(struct net80211_vap, nodes)                                 \
          : offsetof(struct net80211_vap, nodes_ext) - 4u * NET80211_AP_NODE_SLOTS) \
     + 4u * (n))

static inline struct net80211_node **net80211_ap_node_slot(struct net80211_vap *ap, unsigned n)
{
    return (struct net80211_node **)(void *)((uint8_t *)ap + NET80211_AP_NODE_SLOT_OFFSET(n));
}

static inline struct net80211_vap *net80211_sta_vap(void)
{
    return (struct net80211_vap *)(void *)g_ic.sta_vif;
}

static inline struct net80211_vap *net80211_ap_vap(void)
{
    return (struct net80211_vap *)(void *)g_ic.ap_vif;
}

#endif
