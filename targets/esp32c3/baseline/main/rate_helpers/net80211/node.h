/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Layout of a net80211 BSS node: the 1008-byte block that describes a peer
 * (the joined AP for a STA, an associated station for the SoftAP) or an
 * interface's broadcast node. cnx_node_alloc(), wifi_create_sta() and
 * wifi_create_softap() allocate it with the OSI _zalloc hook, and
 * cnx_bss_init() clears all 1008 bytes before filling it in.
 *
 * Offsets come from the retail RV32 code and are pinned by the static
 * assertions below. Name a field only with evidence and record it next to
 * the field; unknown ranges stay reserved_<offset>.
 */
#ifndef NET80211_NODE_H
#define NET80211_NODE_H

#include <stddef.h>
#include <stdint.h>
#include "ic.h"
#include "regdomain.h"

struct net80211_vap;
struct ieee80211_rx_ampdu;              /* net80211/ht.h */
struct ieee80211_tx_ampdu;              /* net80211/ht.h */
struct net80211_ebuf;

struct net80211_psq {
    uint32_t depth;                   /* +0x00: total buffered frames */
    uint32_t tx_pending;              /* +0x04: frames submitted from this queue */
    uint32_t max_depth;               /* +0x08: initialized to 10 */
    uint32_t dropped;                 /* +0x0c: frames rejected or aged out */
    struct net80211_ebuf *head;       /* +0x10 */
    struct net80211_ebuf *tail;       /* +0x14 */
    uint32_t queued;                  /* +0x18: linked frames */
    uint8_t reserved_1c[0x28 - 0x1c];
};

/*
 * Sequence-number spaces in txseqs: one per TID 0-15 plus the non-QoS space;
 * ieee80211_encap_null_data() passes index 16 to ieee80211_send_setup().
 */
#define IEEE80211_NONQOS_TID 16
#define IEEE80211_TID_SIZE   17
#define IEEE80211_RX_SEQ_SIZE 18        /* TIDs 0-16 plus management space 17 */
#define IEEE80211_BA_NUM_TID 8          /* TIDs 0-7 have block-ack state */

/* Bits of net80211_node.flags (+0xc). */
#define NET80211_NODE_F_CONNECTED  0x01u /* clear while connecting: cnx_is_any_node_connecting() */
#define NET80211_NODE_F_QOS        0x02u /* WME parameters were accepted for this peer */
#define NET80211_NODE_F_PWR_MGT    0x10u /* SoftAP station is in power-save mode */
#define NET80211_NODE_F_HT         0x40u /* cnx_node_remove() then calls ieee80211_ht_node_cleanup() */
#define NET80211_NODE_F_SAE_AUTH_STARTED 0x00800000u /* first SAE-auth-done notification initializes the peer PS queue */
#define NET80211_NODE_F_SAE_AUTH_DONE    0x01000000u /* cleared after the authenticated peer joins */
#define NET80211_NODE_F_ASSOC_PENDING 0x02000000u /* SoftAP association request is being processed */

/* Values of peer_phy_mode / phy_mode, derived from negotiated rate sets. */
enum net80211_phy_mode {
    NET80211_PHY_11B = 1,
    NET80211_PHY_11BG = 2,
    NET80211_PHY_11BGN = 3,
    NET80211_PHY_LR = 4,
};

enum net80211_security_protocol {
    NET80211_SECURITY_PROTOCOL_WPA = 1,
    NET80211_SECURITY_PROTOCOL_WAPI = 2,
};

/* Per-AC fields decoded from a WME Parameter element; entries have a 7-byte stride. */
struct net80211_wme_ac_params {
    uint8_t acm;
    uint8_t aifsn;
    uint8_t cw_min;
    uint8_t cw_max;
    uint8_t txop_limit;
    uint8_t noack_policy;            /* +5: ieee80211_encap_esfbuf() sets the QoS Control No-Ack policy for this AC when non-zero */
    uint8_t reserved_06;
};

struct net80211_node {
    struct net80211_vap *vap;        /* +0x0: owning interface; set by cnx_node_alloc(), wifi_create_sta/softap() */
    uint8_t macaddr[6];              /* +0x4: peer address; cnx_node_search() compares, esp_wifi_get_assoc_bssid_internal() copies it as the BSSID */
    uint8_t reserved_00a[0xc - 0xa];
    uint32_t flags;                  /* +0xc: NET80211_NODE_F_* */
    uint8_t wme_uapsd;               /* +0x10: WME QoS Info U-APSD bit */
    uint8_t reserved_011[0x18 - 0x11];
    uint32_t bss_tsf[2];             /* +0x18: beacon/probe-response Timestamp field, low then high word */
    uint32_t local_tsf;              /* +0x20: local receive timestamp used to update STA TSF */
    uint8_t security_protocol;        /* +0x24: 1 WPA/EAPOL, 2 WAPI; cleared when key setup completes */
    uint8_t wme_params_valid;        /* +0x25: a WME Parameter element has been decoded */
    union {  /* +0x26: one storage, read as 16 bits (AID) or as its low byte (station index) */
        uint16_t associd;                /* +0x26: SoftAP: association ID, AID in the low 14 bits; logged as "AID = %d" by cnx_node_leave(), "aid[%d]" by hostap_handle_timer_process() */
        uint8_t ap_index;                /* +0x26: SoftAP station index, passed to ic_ampdu_op() for SoftAP nodes */
    };
    uint16_t intval;                 /* +0x28: beacon interval (TU); cnx_update_bss_more() copies it from the scanned beacon, sta_rx_csa() times the CSA with it */
    uint16_t capinfo;                /* +0x2a: 802.11 Capability Information from beacon/association response */
    uint16_t erp_info;               /* +0x2c: 0x100 | ERP Information byte from the BSS profile */
    uint8_t dtim_period;             /* +0x2e: TIM IE DTIM Period */
    uint8_t dtim_count;              /* +0x2f: TIM IE DTIM Count */
    uint8_t wpa_ie_len;              /* +0x30: bytes in wpa_ie[], 0 when the element was too big ("IEEE80211 ELEMID RSN too big!") */
    uint8_t peer_phy_mode;           /* +0x31: negotiated 11b/g/n/LR mode; ieee80211_setup_phy_mode() derives it from peer rates */
    uint8_t phy_mode;                /* +0x32: 1 = 11b, 2 = 11b/g, 3 = 11b/g/n, 4 = LR; wifi_get_ap_info_process()/wifi_get_sta_list_process() map it to the phy_* bits */
    uint8_t wpa_ie[64];              /* +0x33: SoftAP: copy of the RSN or WPA element of the station (re)association request (hostap_recv_mgmt) */
    uint8_t rate_count;              /* +0x73: entries in rates[]; cnx_update_bss() fills the peer rate set */
    uint8_t rates[12];               /* +0x74: peer supported-rate codes, consumed by assoc request/response builders */
    uint8_t reserved_080[0x83 - 0x80];
    uint8_t lr_rates_id;             /* +0x83: peer LR rate element ID; ieee80211_is_lr_only() tests it, ieee80211_setup_lr_rates() stores element[0] */
    uint8_t lr_rate_count;           /* +0x84: entries in lr_rates[]; ieee80211_setup_lr_rates() appends peer rates found in vap->lr_rates */
    uint8_t lr_rates[2];             /* +0x85: common LR rate codes (ieee80211_setup_lr_rates clears both) */
    uint8_t wme_param_count;         /* +0x87: low nibble of WME QoS Info */
    uint8_t reserved_088;
    uint8_t wme_ac_params[0xa4 - 0x89]; /* +0x89: four 7-byte-stride AC entries; only decoded fields occupy this range */
    int8_t rssi;                     /* +0xa4: smoothed candidate/peer RSSI; wifi_sta_info_t.rssi, the STA disconnect event's rssi, ic_set_sta() */
    int8_t rssi_delta;               /* +0xa5: smoothed change in candidate RSSI, used by cnx_cal_rc_util() */
    int8_t report_rssi;              /* +0xa6: latest unsmoothed RSSI; what esp_wifi_sta_get_rssi() and wifi_ap_record_t report */
    int8_t rc_state_metric;          /* +0xa7: bounded reconnect-candidate state score (-128..15) */
    uint8_t reserved_0a8;
    uint8_t rc_age;                  /* +0xa9: reconnect-candidate probe age, maintained by cnx_rc_update_age() */
    uint8_t reserved_0aa;
    uint8_t chan[2];                 /* +0xab: primary, secondary; cnx_csa_fn_process() updates, wifi_station_save_ap_channel(chan[0]) */
    uint8_t reserved_0ad;
    uint16_t txseqs[IEEE80211_TID_SIZE]; /* +0xae: next tx sequence number per TID; ieee80211_send_setup() post-increments */
    uint8_t reserved_0d0[0xd2 - 0xd0];
    uint16_t rxseqs[IEEE80211_RX_SEQ_SIZE]; /* +0xd2: last received sequence control per TID */
    uint8_t rxseq_reset[IEEE80211_RX_SEQ_SIZE]; /* +0xf6: skip one duplicate check after reset */
    union {                          /* +0x108: SoftAP power-save queue */
        uint8_t psq[40];             /* byte view retained for existing init callers */
        struct net80211_psq psq_state;
    };
    void *wpa_sm;                    /* +0x130: per-station WPA authenticator state passed to wpa_ap_rx_eapol() */
    uint8_t key_index;               /* +0x134: g_ic.keys[] slot; cnx_node_alloc() assigns slot + 7, ic_del_key() takes it */
    uint8_t gtk_index;               /* +0x135: group-key g_ic.keys[] slot; ieee80211_{get,set}_sta_gtk_index() */
    uint8_t auth_pending;            /* +0x136: SoftAP: set when an Authentication frame creates the node (hostap_auth_open, hostap_recv_mgmt); hostap_input() clears it on the first other frame */
    uint8_t rx_key_index[4];         /* +0x137: group receive-key slot selected by IV key ID */
    uint8_t reserved_13b;
    uint8_t inact_timer[20];         /* +0x13c: SoftAP: ETSTimer, 2000 ms periodic: hostap_handle_timer ("inactive timer") */
    uint32_t last_rx_time;           /* +0x150: SoftAP: WIFI_MAC_CLOCK_REG stamp (us); hostap_handle_timer_process() logs "last_rx_time=%x" */
    uint32_t last_rc_update;         /* +0x154: RSSI rate-control update timestamp; hostap_input() limits updates to 100 ms */
    uint8_t reserved_158[0x15c - 0x158];
    uint16_t htcap;                  /* +0x15c: peer HT Capabilities Information (IEEE80211_HTCAP_*), from ieee80211_parse_htcap() */
    uint8_t htparam;                 /* +0x15e: peer A-MPDU Parameters field, from ieee80211_parse_htcap() */
    uint8_t ht_primary_chan;         /* +0x15f: HT Operation primary channel */
    uint8_t ht_secondary_offset;     /* +0x160: HT Operation secondary-channel offset (0, 1 above, 3 below) */
    uint8_t ht_operation_mode;       /* +0x161: low two bits of HT Operation information subset 2 */
    uint8_t ht_basic_mcs_head;       /* +0x162: first Basic MCS Set byte, masked to MCS 0..6 */
    uint8_t ht_rate_count;           /* +0x163: entries in ht_rates[] */
    uint8_t ht_rates[127];           /* +0x164: supported HT MCS indexes; high bit marks a basic rate */
    uint8_t reserved_1e3[0x244 - 0x1e3];
    struct ieee80211_tx_ampdu *tx_ampdu[IEEE80211_BA_NUM_TID]; /* +0x244: per-TID tx BA state (ieee80211_ampdu_request) */
    uint8_t tx_ampdu_active;         /* +0x264: TIDs with a running tx BA session (ADDBA response handler) */
    uint8_t reserved_265[0x268 - 0x265];
    struct ieee80211_rx_ampdu *rx_ampdu[IEEE80211_BA_NUM_TID]; /* +0x268: per-TID rx reorder state ("rap", ampdu_rx_start) */
    uint16_t rx_ampdu_active;        /* +0x288: TIDs with rx reorder state */
    uint8_t phy_lr;                  /* +0x28a: non-zero sets the phy_lr bit of wifi_ap_record_t / wifi_sta_info_t */
    uint8_t authmode;                /* +0x28b: public wifi_auth_mode_t; wifi_ap_record_t.authmode, cnx_get_authtype_strength() */
    uint8_t reserved_28c[0x29c - 0x28c];
    struct net80211_sta_security sta_security; /* +0x29c: copied to/from g_ic.sta_security by cnx_update_bss_more(), cnx_do_handoff() */
    uint32_t rx_timestamp;           /* +0x2a8: receive timestamp (ebuf ctrl word 1, WIFI_MAC_CLOCK_REG time) of the last management frame; hostap_recv_mgmt() stores it, cnx_bss_alloc() ages nodes against WIFI_MAC_CLOCK_REG */
    struct wifi_country country;     /* +0x2ac: copied to wifi_ap_record_t.country when schan is set */
    uint8_t ant;                     /* +0x2b8: antenna; wifi_ant_to_ant_type() gives wifi_ap_record_t.ant */
    union {                          /* +0x2b9: complete 16-byte OBSS Scan Parameters IE */
        uint8_t obss_scan_params[16]; /* ieee80211_parse_obss_scan_param() copies ID, length and 14-byte body */
        struct {
            uint8_t reserved_2b9[0x2bf - 0x2b9];
            uint8_t obss_trigger_interval[2]; /* +0x2bf: STA: trigger interval in seconds, unaligned LE16; cnx_start_obss_scan() defaults it to 120 */
            uint8_t reserved_2c1[0x2c9 - 0x2c1];
        };
    };
    uint8_t reserved_2c9[0x2cc - 0x2c9];
    uint8_t obss_scan_timer[20];     /* +0x2cc: STA: ETSTimer: cnx_obss_scan_timeout */
    uint32_t obss_intolerant_chans;  /* +0x2e0: STA: channel bitmap sent as the 20/40 BSS Intolerant Channel Report (element 73) by cnx_obss_scan_done_cb() */
    uint32_t obss_coex_info;         /* +0x2e4: STA: 20/40 BSS Coexistence element (72) information byte; cnx_obss_scan_done_cb() sets bit 2 (20 MHz BSS width request) */
    uint32_t ht2040_coex;            /* +0x2e8: joined AP advertises 20/40 BSS Coexistence support in Extended Capabilities */
    /* +0x2ec..+0x2f3: rate selection, named after the ieee80211_set_max_rate() logs
       "set max rate: from <rate=%d, phy=%d, sig=%d> ..." and
       "sig_b=%d, sig_g=%d, sig_n=%d, max_b=%d, max_g=%d, max_n=%d". */
    uint8_t max_b;                   /* +0x2ec: highest 11b candidate rate */
    uint8_t max_g;                   /* +0x2ed: highest 11g candidate rate */
    uint8_t max_n;                   /* +0x2ee: highest 11n candidate rate */
    uint8_t max_rate;                /* +0x2ef: selected rate ("rate=%d") */
    uint8_t sig_b;                   /* +0x2f0 */
    uint8_t sig_g;                   /* +0x2f1 */
    uint8_t sig_n;                   /* +0x2f2 */
    uint8_t sig;                     /* +0x2f3: sig_b/g/n of the selected phy ("sig=%d") */
    uint8_t reserved_2f4[0x2f7 - 0x2f4];
    uint8_t spp_amsdu;               /* +0x2f7: peer SPP A-MSDU capability; ieee80211_get_spp() returns it and ppInstallKey()/esp_wifi_set_ap_key_internal() pass it to ic_set_key() */
    uint8_t ftm_responder;           /* +0x2f8: wifi_ap_record_t.ftm_responder */
    uint8_t is_mesh;                 /* +0x2f9: SoftAP: hostap_recv_mgmt() stores whether the auth frame carries the ESP-WIFI-MESH vendor IE */
    uint8_t non_mesh_connections;    /* +0x2fa: remaining non-mesh stations accepted while mesh is enabled; configured by esp_wifi_set_non_mesh_connections() and adjusted on join/leave */
    uint8_t pmf_enabled;             /* +0x2fb: management frame protection negotiated; SA Query send/receive refuse without it, offchan_txop_start() protects robust action frames when set */
    uint8_t sa_query_pending;        /* +0x2fc: set when sta_try_sa_query_process() logs "starting SA query procedure", cleared on timeout */
    uint8_t disconnect_pending;      /* +0x2fd: deauth/disassoc queued; hostap timer flushes the PS queue instead of applying inactivity */
    uint16_t sa_query_trans_id;      /* +0x2fe: SA Query transaction ID sent by sta_try_sa_query_process() (random, then +1 per retry) */
    uint32_t sa_query_count;         /* +0x300: SA Queries sent; logged as "No response to %d SA Queries" */
    uint8_t sa_query_retry_timer[20]; /* +0x304: ETSTimer, 200 ms periodic: sta_try_sa_query */
    uint8_t sa_query_timeout_timer[20]; /* +0x318: ETSTimer, 1024 ms one-shot: sta_sa_query_timeout */
    uint8_t owe_transition_bssid[6]; /* +0x32c: open half of an OWE transition pair */
    uint16_t max_idle_period;        /* +0x332: BSS Max Idle Period (1000 TU); ieee80211_set_bss_max_idle_period() logs "BSS max idle period:%d(1000TU)" */
    uint8_t max_idle_protected_keepalive; /* +0x334: bit 0 of the element options; logged as "protected keep alive:%s" */
    uint8_t reserved_335[0x338 - 0x335];
    uint8_t *rsnxe_ie;               /* +0x338: heap copy of the RSNXE */
    uint8_t bss_retry;               /* +0x33c: from nvs sta_bss_retry; cnx_bss_init() logs "updated connection retries to %d" */
    uint8_t rsn_ie_len;              /* +0x33d: bytes stored in rsn_ie[] */
    uint8_t rsn_ie[64];              /* +0x33e: complete RSN IE used for the connection */
    uint8_t sae_h2e;                 /* +0x37e: copied from g_ic.sae_h2e */
    uint8_t sae_pk;                  /* +0x37f: copied from g_ic.sae_pk */
    uint8_t ssid[32];                /* +0x380: cnx_auth_done() copies the SSID here; wifi_ap_record_t.ssid */
    uint32_t sa_query_started_at;    /* +0x3a0: SoftAP MAC-clock sample when an SA Query begins */
    uint8_t sae_auth_seq;            /* +0x3a4: last SoftAP SAE authentication sequence, for duplicate rejection */
    uint8_t reserved_3a5[0x3a8 - 0x3a5];
    uint8_t *assoc_rsnxe_ie;         /* +0x3a8: RSNXE in the current association request */
    uint16_t assoc_rsnxe_len;        /* +0x3ac: complete assoc_rsnxe_ie length */
    uint8_t pairwise_cipher;         /* +0x3ae: authenticator-selected pairwise cipher for the association */
    uint8_t reserved_3af;
    uint16_t leave_reason;           /* +0x3b0: reason code reported when the station leaves; cnx_node_leave() logs "reason = %d" */
    uint16_t auth_algorithm;         /* +0x3b2: algorithm placed in the last constructed Authentication frame */
    uint8_t assoc_comeback_retries;  /* +0x3b4: sta_recv_assoc(): temporary-refusal comebacks taken (at most 1) */
    uint8_t wps;                     /* +0x3b5: wifi_ap_record_t.wps */
    uint8_t nonht_counted;           /* +0x3b6: peer is included in vap.nonht_sta_count */
    uint8_t reserved_3b7;
    uint8_t *rsn_override_ie;        /* +0x3b8: heap copy of the RSN Override element */
    uint8_t *rsn_override_2_ie;      /* +0x3bc: heap copy of the second RSN Override element */
    uint8_t *rsn_selection_ie;       /* +0x3c0: RSN Selection element in the current association request */
    uint8_t rc_skip;                 /* +0x3c4: non-zero excludes this reconnect candidate; cleared for blacklist fallback */
    uint8_t reserved_3c5[0x3c8 - 0x3c5];
    uint8_t *owe_dh_ie;              /* +0x3c8: Diffie-Hellman Parameter element in the current OWE association request */
    uint8_t owe_dh_ie_len;           /* +0x3cc: owe_dh_ie body length */
    uint8_t owe_transition_ssid_len; /* +0x3cd: SSID length of the OWE open half */
    uint8_t owe_transition_ssid[32]; /* +0x3ce: SSID of the OWE open half */
    uint8_t reserved_3ee[0x3f0 - 0x3ee];
};

_Static_assert(offsetof(struct net80211_node, vap) == 0x0, "vap");
_Static_assert(offsetof(struct net80211_node, macaddr) == 0x4, "macaddr");
_Static_assert(offsetof(struct net80211_node, flags) == 0xc, "flags");
_Static_assert(sizeof(struct net80211_wme_ac_params) == 7, "WME AC stride");
_Static_assert(offsetof(struct net80211_wme_ac_params, noack_policy) == 5, "WME AC no-ack policy");
_Static_assert(offsetof(struct net80211_node, wme_uapsd) == 0x10, "wme_uapsd");
_Static_assert(offsetof(struct net80211_node, security_protocol) == 0x24, "security_protocol");
_Static_assert(offsetof(struct net80211_node, wme_params_valid) == 0x25, "wme_params_valid");
_Static_assert(offsetof(struct net80211_node, wme_param_count) == 0x87, "wme_param_count");
_Static_assert(offsetof(struct net80211_node, wme_ac_params) == 0x89, "wme_ac_params");
_Static_assert(offsetof(struct net80211_node, rssi_delta) == 0xa5,
               "rssi_delta");
_Static_assert(offsetof(struct net80211_node, report_rssi) == 0xa6,
               "report_rssi");
_Static_assert(offsetof(struct net80211_node, rc_state_metric) == 0xa7,
               "rc_state_metric");
_Static_assert(offsetof(struct net80211_node, rc_age) == 0xa9, "rc_age");
_Static_assert(offsetof(struct net80211_node, associd) == 0x26, "associd");
_Static_assert(offsetof(struct net80211_node, intval) == 0x28, "intval");
_Static_assert(offsetof(struct net80211_node, bss_tsf) == 0x18, "bss_tsf");
_Static_assert(offsetof(struct net80211_node, local_tsf) == 0x20, "local_tsf");
_Static_assert(offsetof(struct net80211_node, capinfo) == 0x2a, "capinfo");
_Static_assert(offsetof(struct net80211_node, erp_info) == 0x2c, "erp_info");
_Static_assert(offsetof(struct net80211_node, dtim_period) == 0x2e,
               "dtim_period");
_Static_assert(offsetof(struct net80211_node, dtim_count) == 0x2f,
               "dtim_count");
_Static_assert(offsetof(struct net80211_node, chan) == 0xab, "chan");
_Static_assert(offsetof(struct net80211_node, ap_index) == 0x26, "ap_index");
_Static_assert(offsetof(struct net80211_node, txseqs) == 0xae, "txseqs");
_Static_assert(offsetof(struct net80211_node, rxseqs) == 0xd2, "rxseqs");
_Static_assert(offsetof(struct net80211_node, rxseq_reset) == 0xf6, "rxseq_reset");
_Static_assert(offsetof(struct net80211_node, key_index) == 0x134, "key_index");
_Static_assert(offsetof(struct net80211_node, wpa_sm) == 0x130, "wpa_sm");
_Static_assert(offsetof(struct net80211_node, gtk_index) == 0x135, "gtk_index");
_Static_assert(offsetof(struct net80211_node, rx_key_index) == 0x137, "rx_key_index");
_Static_assert(offsetof(struct net80211_node, htcap) == 0x15c, "htcap");
_Static_assert(offsetof(struct net80211_node, htparam) == 0x15e, "htparam");
_Static_assert(offsetof(struct net80211_node, ht_primary_chan) == 0x15f, "ht_primary_chan");
_Static_assert(offsetof(struct net80211_node, ht_secondary_offset) == 0x160, "ht_secondary_offset");
_Static_assert(offsetof(struct net80211_node, ht_operation_mode) == 0x161, "ht_operation_mode");
_Static_assert(offsetof(struct net80211_node, ht_basic_mcs_head) == 0x162, "ht_basic_mcs_head");
_Static_assert(offsetof(struct net80211_node, ht_rate_count) == 0x163, "ht_rate_count");
_Static_assert(offsetof(struct net80211_node, ht_rates) == 0x164, "ht_rates");
_Static_assert(offsetof(struct net80211_node, tx_ampdu) == 0x244, "tx_ampdu");
_Static_assert(offsetof(struct net80211_node, tx_ampdu_active) == 0x264, "tx_ampdu_active");
_Static_assert(offsetof(struct net80211_node, rx_ampdu) == 0x268, "rx_ampdu");
_Static_assert(offsetof(struct net80211_node, rx_ampdu_active) == 0x288, "rx_ampdu_active");
_Static_assert(offsetof(struct net80211_node, psq) == 0x108, "psq");
_Static_assert(offsetof(struct net80211_node, psq_state) == 0x108, "psq_state");
_Static_assert(offsetof(struct net80211_psq, tx_pending) == 0x04, "psq tx_pending");
_Static_assert(offsetof(struct net80211_psq, max_depth) == 0x08, "psq max_depth");
_Static_assert(offsetof(struct net80211_psq, dropped) == 0x0c, "psq dropped");
_Static_assert(offsetof(struct net80211_psq, head) == 0x10, "psq head");
_Static_assert(offsetof(struct net80211_psq, tail) == 0x14, "psq tail");
_Static_assert(offsetof(struct net80211_psq, queued) == 0x18, "psq queued");
_Static_assert(sizeof(struct net80211_psq) == 40, "psq size");
_Static_assert(offsetof(struct net80211_node, auth_pending) == 0x136, "auth_pending");
_Static_assert(offsetof(struct net80211_node, inact_timer) == 0x13c, "inact_timer");
_Static_assert(offsetof(struct net80211_node, last_rx_time) == 0x150, "last_rx_time");
_Static_assert(offsetof(struct net80211_node, last_rc_update) == 0x154, "last_rc_update");
_Static_assert(offsetof(struct net80211_node, phy_mode) == 0x32, "phy_mode");
_Static_assert(offsetof(struct net80211_node, peer_phy_mode) == 0x31, "peer_phy_mode");
_Static_assert(offsetof(struct net80211_node, wpa_ie_len) == 0x30, "wpa_ie_len");
_Static_assert(offsetof(struct net80211_node, wpa_ie) == 0x33, "wpa_ie");
_Static_assert(offsetof(struct net80211_node, rate_count) == 0x73, "rate_count");
_Static_assert(offsetof(struct net80211_node, rates) == 0x74, "rates");
_Static_assert(offsetof(struct net80211_node, lr_rates_id) == 0x83, "lr_rates_id");
_Static_assert(offsetof(struct net80211_node, lr_rate_count) == 0x84, "lr_rate_count");
_Static_assert(offsetof(struct net80211_node, lr_rates) == 0x85, "lr_rates");
_Static_assert(offsetof(struct net80211_node, rssi) == 0xa4, "rssi");
_Static_assert(offsetof(struct net80211_node, report_rssi) == 0xa6, "report_rssi");
_Static_assert(offsetof(struct net80211_node, phy_lr) == 0x28a, "phy_lr");
_Static_assert(offsetof(struct net80211_node, authmode) == 0x28b, "authmode");
_Static_assert(offsetof(struct net80211_node, sta_security) == 0x29c, "sta_security");
_Static_assert(offsetof(struct net80211_node, rx_timestamp) == 0x2a8, "rx_timestamp");
_Static_assert(offsetof(struct net80211_node, country) == 0x2ac, "country");
_Static_assert(offsetof(struct net80211_node, ant) == 0x2b8, "ant");
_Static_assert(offsetof(struct net80211_node, max_b) == 0x2ec, "max_b");
_Static_assert(offsetof(struct net80211_node, max_g) == 0x2ed, "max_g");
_Static_assert(offsetof(struct net80211_node, max_n) == 0x2ee, "max_n");
_Static_assert(offsetof(struct net80211_node, max_rate) == 0x2ef, "max_rate");
_Static_assert(offsetof(struct net80211_node, sig_b) == 0x2f0, "sig_b");
_Static_assert(offsetof(struct net80211_node, sig_g) == 0x2f1, "sig_g");
_Static_assert(offsetof(struct net80211_node, sig_n) == 0x2f2, "sig_n");
_Static_assert(offsetof(struct net80211_node, sig) == 0x2f3, "sig");
_Static_assert(offsetof(struct net80211_node, spp_amsdu) == 0x2f7, "spp_amsdu");
_Static_assert(offsetof(struct net80211_node, ftm_responder) == 0x2f8, "ftm_responder");
_Static_assert(offsetof(struct net80211_node, ssid) == 0x380, "ssid");
_Static_assert(offsetof(struct net80211_node, sa_query_started_at) == 0x3a0,
               "sa_query_started_at");
_Static_assert(offsetof(struct net80211_node, sae_auth_seq) == 0x3a4,
               "sae_auth_seq");
_Static_assert(offsetof(struct net80211_node, assoc_rsnxe_ie) == 0x3a8,
               "assoc_rsnxe_ie");
_Static_assert(offsetof(struct net80211_node, assoc_rsnxe_len) == 0x3ac,
               "assoc_rsnxe_len");
_Static_assert(offsetof(struct net80211_node, pairwise_cipher) == 0x3ae,
               "pairwise_cipher");
_Static_assert(offsetof(struct net80211_node, rsnxe_ie) == 0x338, "rsnxe_ie");
_Static_assert(offsetof(struct net80211_node, rsn_ie_len) == 0x33d,
               "rsn_ie_len");
_Static_assert(offsetof(struct net80211_node, rsn_ie) == 0x33e, "rsn_ie");
_Static_assert(offsetof(struct net80211_node, sae_h2e) == 0x37e, "sae_h2e");
_Static_assert(offsetof(struct net80211_node, sae_pk) == 0x37f, "sae_pk");
_Static_assert(offsetof(struct net80211_node, wps) == 0x3b5, "wps");
_Static_assert(offsetof(struct net80211_node, nonht_counted) == 0x3b6,
               "nonht_counted");
_Static_assert(offsetof(struct net80211_node, rsn_override_ie) == 0x3b8,
               "rsn_override_ie");
_Static_assert(offsetof(struct net80211_node, rsn_override_2_ie) == 0x3bc,
               "rsn_override_2_ie");
_Static_assert(offsetof(struct net80211_node, rsn_selection_ie) == 0x3c0,
               "rsn_selection_ie");
_Static_assert(offsetof(struct net80211_node, rc_skip) == 0x3c4, "rc_skip");
_Static_assert(offsetof(struct net80211_node, owe_dh_ie) == 0x3c8,
               "owe_dh_ie");
_Static_assert(offsetof(struct net80211_node, owe_dh_ie_len) == 0x3cc,
               "owe_dh_ie_len");
_Static_assert(offsetof(struct net80211_node, owe_transition_ssid_len) == 0x3cd,
               "owe_transition_ssid_len");
_Static_assert(offsetof(struct net80211_node, owe_transition_ssid) == 0x3ce,
               "owe_transition_ssid");
_Static_assert(offsetof(struct net80211_node, obss_trigger_interval) == 0x2bf, "obss_trigger_interval");
_Static_assert(offsetof(struct net80211_node, obss_scan_params) == 0x2b9, "obss_scan_params");
_Static_assert(sizeof(((struct net80211_node *)0)->obss_scan_params) == 16, "obss_scan_params size");
_Static_assert(offsetof(struct net80211_node, obss_scan_timer) == 0x2cc, "obss_scan_timer");
_Static_assert(offsetof(struct net80211_node, obss_intolerant_chans) == 0x2e0, "obss_intolerant_chans");
_Static_assert(offsetof(struct net80211_node, obss_coex_info) == 0x2e4, "obss_coex_info");
_Static_assert(offsetof(struct net80211_node, ht2040_coex) == 0x2e8,
               "ht2040_coex");
_Static_assert(offsetof(struct net80211_node, is_mesh) == 0x2f9, "is_mesh");
_Static_assert(offsetof(struct net80211_node, non_mesh_connections) == 0x2fa,
               "non_mesh_connections");
_Static_assert(offsetof(struct net80211_node, pmf_enabled) == 0x2fb, "pmf_enabled");
_Static_assert(offsetof(struct net80211_node, sa_query_pending) == 0x2fc, "sa_query_pending");
_Static_assert(offsetof(struct net80211_node, disconnect_pending) == 0x2fd, "disconnect_pending");
_Static_assert(offsetof(struct net80211_node, sa_query_trans_id) == 0x2fe, "sa_query_trans_id");
_Static_assert(offsetof(struct net80211_node, sa_query_count) == 0x300, "sa_query_count");
_Static_assert(offsetof(struct net80211_node, sa_query_retry_timer) == 0x304, "sa_query_retry_timer");
_Static_assert(offsetof(struct net80211_node, sa_query_timeout_timer) == 0x318, "sa_query_timeout_timer");
_Static_assert(offsetof(struct net80211_node, owe_transition_bssid) == 0x32c,
               "owe_transition_bssid");
_Static_assert(offsetof(struct net80211_node, max_idle_period) == 0x332, "max_idle_period");
_Static_assert(offsetof(struct net80211_node, max_idle_protected_keepalive) == 0x334, "max_idle_protected_keepalive");
_Static_assert(offsetof(struct net80211_node, bss_retry) == 0x33c, "bss_retry");
_Static_assert(offsetof(struct net80211_node, leave_reason) == 0x3b0, "leave_reason");
_Static_assert(offsetof(struct net80211_node, auth_algorithm) == 0x3b2, "auth_algorithm");
_Static_assert(offsetof(struct net80211_node, assoc_comeback_retries) == 0x3b4, "assoc_comeback_retries");
_Static_assert(sizeof(struct net80211_node) == 1008, "cnx_node_alloc() allocates 1008 bytes");

#endif
