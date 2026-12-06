/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Layout of g_ic, the ieee80211com instance shared by libnet80211, libpp and
 * wpa_supplicant. The retail object defines the storage (.bss.g_ic, 0x2f8
 * bytes); this header only names what is known about it.
 *
 * Offsets come from the retail RV32 code (tools/structmap.py) and are
 * pinned by the static assertions below. Unnamed ranges are reserved: they
 * are still accessed by code that uses raw offsets. Name a field only with
 * evidence (a single-purpose accessor, an ESP-IDF consumer, or a copy from a
 * documented structure) and record that evidence next to it.
 *
 * Migrating a file: include "net80211/ic.h", replace `extern uint8_t g_ic[]`
 * and raw offsets with fields, then run tools/codegen_diff.py (identical
 * code needs nothing more) or tools/regress.py --changed.
 */
#ifndef NET80211_IC_H
#define NET80211_IC_H

#include <stddef.h>
#include <stdint.h>

struct net80211_ebuf;
struct net80211_scan;

/*
 * Internal authentication modes. Same values as the enum in ESP-IDF
 * components/wpa_supplicant/esp_supplicant/src/esp_wifi_driver.h, which
 * consumes them through esp_wifi_sta_get_prof_authmode_internal().
 */
enum net80211_authmode {
    NET80211_AUTH_NONE = 0x01,
    NET80211_AUTH_WPA_UNSPEC = 0x02,
    NET80211_AUTH_WPA_PSK = 0x03,
    NET80211_AUTH_WPA2_ENT = 0x04,
    NET80211_AUTH_WPA2_PSK = 0x05,
    NET80211_AUTH_WPA_CCKM = 0x06,
    NET80211_AUTH_WPA2_CCKM = 0x07,
    NET80211_AUTH_WPA2_PSK_SHA256 = 0x08,
    NET80211_AUTH_WPA3_PSK = 0x09,
    NET80211_AUTH_WPA2_ENT_SHA256 = 0x0a,
    NET80211_AUTH_WAPI_PSK = 0x0b,
    NET80211_AUTH_WAPI_CERT = 0x0c,
    NET80211_AUTH_WPA2_ENT_SHA384_SUITE_B = 0x0d,
    NET80211_AUTH_WPA2_FT_PSK = 0x0e,
    NET80211_AUTH_WPA3_OWE = 0x0f,
    NET80211_AUTH_WPA3_PSK_EXT_KEY = 0x10,
    NET80211_AUTH_WPA3_DPP = 0x11,
    NET80211_AUTH_WPA3_FT_SAE = 0x12,
};

/* Internal cipher IDs returned by rsn_cipher()/wpa_cipher(). */
enum net80211_cipher_id {
    NET80211_CIPHER_NONE = 0,
    NET80211_CIPHER_TKIP = 1,
    NET80211_CIPHER_AES_OCB = 2,
    NET80211_CIPHER_CCMP = 3,
    NET80211_CIPHER_WEP = 6,
    NET80211_CIPHER_WEP40 = 7,
    NET80211_CIPHER_WEP104 = 8,
    NET80211_CIPHER_AES_CMAC_128 = 9,
    NET80211_CIPHER_SMS4 = 10,
    NET80211_CIPHER_GCMP = 11,
    NET80211_CIPHER_GCMP_256 = 12,
    NET80211_CIPHER_BIP_GMAC_128 = 13,
    NET80211_CIPHER_BIP_GMAC_256 = 14,
    NET80211_CIPHER_INVALID = 32,
};

/* Bits of ieee80211com.flags (+0x1c). */
#define NET80211_IC_F_SHORTSLOT 0x00000400u
#define NET80211_IC_F_SCAN_CONNECT_PENDING 0x00004000u
#define NET80211_IC_F_USEPROT   0x00100000u
/* ieee80211_beacon_construct() sets the ERP element's Barker_Preamble_Mode
   bit from it (FreeBSD IEEE80211_F_USEBARKER, same value). */
#define NET80211_IC_F_USEBARKER 0x00200000u
/* ieee80211_beacon_construct() sends an empty SSID element when it is set
   (as for nvs ap.hidden); FreeBSD IEEE80211_F_HIDESSID, same value. */
#define NET80211_IC_F_HIDE_SSID 0x08000000u

/* Bit positions in ieee80211com.no_11b_rate (+0x1d4). */
#define NET80211_IC_NO_11B_STA_SHIFT 4u
#define NET80211_IC_NO_11B_AP_SHIFT  5u

/* Bits of ieee80211com.ht2040_flags (+0x23c). */
#define NET80211_IC_HT2040_COEX_ENABLED 0x01u

/*
 * Negotiated STA security profile. The same 12-byte layout is embedded in
 * each BSS node at +668; cnx_update_bss_more() and cnx_do_handoff() copy it
 * field by field between the two.
 *
 * dot11_authmode (+0x0) is named after sta_recv_mgmt()'s log line "Received
 * auth with algo %d, expected algo %d, dot11_authmode %d", which prints it.
 * It is not the 802.11 Authentication Algorithm Number: for the same
 * exchange ieee80211_auth_construct() writes algorithm 1 for shared key, 2
 * for FT and 3 for SAE while this byte is 2, 8 and 6. Values and their
 * retail uses:
 *   1     sta_recv_mgmt() accepts a shared-key (algo 1) reply to an open
 *         (algo 0) request only with 1;
 *   2     sta_auth_open()/sta_auth_shared() set it on status 13 (algorithm
 *         not supported) and retry; auth_construct() sends algorithm 1 for
 *         transaction 1 with it;
 *   1, 2  ieee80211_sta_new_state() finishes the connection at association
 *         (cnx_auth_done(), no key handshake);
 *   2, 4  sta_auth_shared() accepts a challenge;
 *   4, 6  sta_auth_sae() parses SAE frames;
 *   3     parse_rsn() default and parse_wpa() (WPA v1);
 *   5     parse_wpa() with an Enterprise AKM;
 *   6     parse_rsn() SAE AKMs (SAE authentication, 4 s AUTH timer);
 *   7     ieee80211_sta_new_state() starts the WAPI handshake for it (or
 *         for a WAPI authmode);
 *   8     parse_rsn() FT-PSK (auth_construct() appends the cached FT IEs);
 *   9     parse_rsn() OWE.
 * Values 1, 2 and 4 are consistent with FreeBSD net80211's enum
 * ieee80211_authmode (OPEN, SHARED, AUTO), whose naming this code follows,
 * and 3/5 loosely with its 8021X/WPA; 6 to 9 would be Espressif additions.
 * No writer of 1, 4 or 7 has been identified yet, so enum names are not
 * asserted here.
 */
struct net80211_sta_security {
    union {
        uint16_t auth_word;          /* +0x0: read as one halfword by prof_is_wpa */
        struct {
            uint8_t dot11_authmode;  /* +0x0: see above */
            uint8_t authmode;        /* +0x1: enum net80211_authmode */
        };
    };
    uint8_t pairwise_cipher;         /* +0x2: passed to wpa_set_bss() as a WPA_CIPHER bit index */
    uint8_t reserved_03;
    uint8_t group_cipher;            /* +0x4: likewise */
    uint8_t reserved_05;
    uint8_t reset_nvs_pmk;           /* +0x6: esp_wifi_sta_{get,set}_reset_nvs_pmk_internal */
    uint8_t ap_notify_completed_rsne; /* +0x7: esp_wifi_sta_is_ap_notify_completed_rsne_internal */
    uint16_t pmf_config;             /* +0x8: esp_wifi_sta_pmf_enabled(); copied from BSS +676 */
    uint8_t mgmt_group_cipher;       /* +0xa: mapped by esp_wifi_sta_get_mgmt_group_cipher */
    uint8_t sae_seq;                 /* +0xb: SAE frame accepted last; sta_auth_sae() stores the sequence (1 commit), clears it on 2 (confirm); cleared by cnx_do_handoff */
};

/*
 * Antenna configuration, the same layout as ESP-IDF wifi_ant_config_t
 * (esp_wifi_types_generic.h). wifi_ant_config_check() validates it with the
 * messages "invalid wifi antenna: rx=%d, tx=%d default=%d" and "If tx ant is
 * WIFI_ANT_AUTO, also need to set rx ant to WIFI_ANT_AUTO".
 */
struct net80211_ant_config {
    uint32_t rx_ant_mode;            /* +0x0: wifi_ant_mode_t */
    uint32_t rx_ant_default;         /* +0x4: wifi_ant_t, used when rx_ant_mode is WIFI_ANT_MODE_AUTO */
    uint32_t tx_ant_mode;            /* +0x8: wifi_ant_mode_t */
    uint8_t enabled_ant0 : 4;        /* +0xc: antenna index for WIFI_ANT_ANT0 */
    uint8_t enabled_ant1 : 4;        /*       antenna index for WIFI_ANT_ANT1 */
    uint8_t reserved_0d[3];
};

struct ieee80211com {
    uint8_t *cnx_mgr;                /* +0x0: &g_cnxMgr, stored by ieee80211_cnx_attach() */
    struct net80211_scan *scan;      /* +0x4: g_scan, stored by ieee80211_scan_attach() (scan.h) */
    uint8_t reserved_008[0x10 - 0x8];
    uint8_t *sta_vif;                /* +0x10: STA interface, NULL when STA is not created */
    uint8_t *ap_vif;                 /* +0x14: SoftAP interface, NULL when SoftAP is not created */
    uint8_t reserved_018[0x1c - 0x18];
    uint32_t flags;                  /* +0x1c: shared 802.11 state flags; short-slot/protection bits are maintained by STA association and beacon construction */
    uint8_t reserved_020[0x28 - 0x20];
    void *appie[11];                 /* +0x28: esp_wifi_get_appie_internal(), wifi_appie_t index */
    uint8_t appie_direct[11];        /* +0x54: ieee80211_set_appie(): appie[n] points at caller storage, not a copy */
    uint8_t reserved_05f[0x74 - 0x5f];
    uint32_t mesh_enabled;           /* +0x74: non-zero while ESP-WIFI-MESH is active */
    uint8_t reserved_078[0x88 - 0x78];
    void *user_ie[5];                /* +0x88: wifi_get_user_ie(), vendor IE type index */
    void *user_ie_mfr_recv_cb;       /* +0x9c: wifi_{un,}register_user_ie_manufacturer_recv_cb() */
    void *vnd_ie[5][2];              /* +0xa0: esp_wifi_set_vendor_ie(): [wifi_vendor_ie_type_t][wifi_vendor_ie_id_t] */
    void *vnd_ie_cb;                 /* +0xc8: wifi_set_vnd_ie_cb_process() */
    void *vnd_ie_cb_ctx;             /* +0xcc: wifi_set_vnd_ie_cb_process() */
    uint8_t reserved_0d0[0x130 - 0xd0];
    struct { void *first; void **last; } scan_ap_list; /* +0x130: scan result queue: esp_wifi_scan_get_cur_ap_record() pops, scan_done() matches */
    uint8_t reserved_138[0x140 - 0x138];
    void *keys[25];                  /* +0x140: ieee80211_{get,set}_key(), clear_ic_key() (index <= 24) */
    struct net80211_ebuf *pending_tx_head;  /* +0x1a4: off-channel TX queue, drained by ieee80211_output_pending_eb() */
    struct net80211_ebuf **pending_tx_tail; /* +0x1a8: tail link of pending_tx_head */
    uint16_t aid_bitmap;             /* +0x1ac: cnx_node_join() sets, cnx_node_leave() clears the node's AID bit */
    uint8_t tim_bitctl;              /* +0x1ae: SoftAP TIM Bitmap Control; ieee80211_set_tim() sets bit 0 for the BSS (group-addressed) node */
    uint8_t tim_bitmap[5];           /* +0x1af: SoftAP TIM partial virtual bitmap, bit (AID & 7) of byte AID >> 3 (ieee80211_set_tim) */
    void *wpa_cb;                    /* +0x1b4: esp_wifi_register_wpa_cb_internal() */
    void *wpa2_cb;                   /* +0x1b8: esp_wifi_register_wpa2_cb_internal() */
    void *wps_cb;                    /* +0x1bc: wifi_set_wps_cb_process() */
    void *raw_80211_tx_cb;           /* +0x1c0: esp_wifi_register_80211_tx_cb(); cleared by freedom_deinit */
    void *locp_recv_cb;              /* +0x1c4: ieee80211_rfid_locp_recv{,_reset}() */
    uint32_t mt_key_mask[2];         /* +0x1c8: ieee80211_mt_key_{is,set,clear}_mask(), _is_mask_zero() */
    uint8_t espnow_init_flag;        /* +0x1d0: ieee80211_espnow_{get,set}_init_flag() */
    uint8_t reserved_1d1[0x1d4 - 0x1d1];
    uint8_t no_11b_rate;             /* +0x1d4: bit 4 STA, bit 5 SoftAP: esp_wifi_config_11b_rate() logs "disable sta/ap 11b rate" */
    uint8_t reserved_1d5;
    uint8_t rx_ba_index_used[8];     /* +0x1d6: ampdu_{alloc,free}_rx_ba_index() hardware BA slots (STA 0-1, AP 2-7) */
    uint8_t reserved_1de[0x1e4 - 0x1de];
    uint8_t csa_new_chan;            /* +0x1e4: ieee80211_add_csa() */
    uint8_t csa_new_secondary;       /* +0x1e5: cnx_softap_csa() stores channel[1] beside csa_new_chan */
    uint8_t active_node_count;       /* +0x1e6: ic_set_sta() ++ on add, -- (floored at 0) on remove */
    uint8_t csa_in_progress;         /* +0x1e7: set by cnx_softap_csa()/sta_rx_csa(), cleared by cnx_csa_fn_process() */
    uint8_t csa_count;               /* +0x1e8: ieee80211_add_csa() */
    uint8_t init_state;              /* +0x1e9: esp_wifi_get_user_init_flag_internal() (>= 2 when inited) */
    uint8_t ic_ready;                /* +0x1ea: set to 1 by wifi_init_process() after zeroing g_ic; gates _do_wifi_{start,stop}() */
    uint8_t promiscuous;             /* +0x1eb: esp_wifi_get_promiscuous() (== 1 when enabled) */
    uint8_t sta_wep_key[16];         /* +0x1ec: parsed WEP key installed for STA key slots 4 and 5 */
    struct net80211_sta_security sta_security; /* +0x1fc */
    uint8_t ap_mac[6];               /* +0x208: SoftAP MAC; wifi_get_macaddr(WIFI_IF_AP), wifi_set_mac_process() */
    uint8_t sta_mac[6];              /* +0x20e: STA MAC; wifi_get_macaddr(WIFI_IF_STA), wifi_set_mac_process() */
    uint8_t beacon_update_pending;   /* +0x214: ieee80211_hostap_send_beacon_process() rebuilds the beacon when 1, then clears it */
    uint8_t storage;                 /* +0x215: esp_wifi_set_storage() (0=FLASH, 1=RAM) */
    uint8_t reserved_216[0x218 - 0x216];
    uint8_t connect_led_enabled;     /* +0x218: cnx_sta_connect_cmd() arms the 50 ms connect LED timer when 1 */
    uint8_t reserved_219;
    uint8_t connect_led_state;       /* +0x21a: toggled by cnx_sta_connect_led_timer_cb() and the enabled beacon path */
    uint8_t sta_ip_set;              /* +0x21b: esp_wifi_internal_set_sta_ip() sets it after the initialized/started guards */
    uint8_t reserved_21c[0x228 - 0x21c];
    struct net80211_ant_config ant_config; /* +0x228: wifi_ant_update(), wifi_ant_config_check() */
    uint8_t reserved_238[0x23c - 0x238];
    uint32_t ht2040_flags;           /* +0x23c: bit 0 = 20/40 coexistence (wifi_ioctl_ht2040_get) */
    uint32_t wpa2_ent_state;         /* +0x240: esp_wifi_set_wpa2_ent_state_internal() */
    uint8_t hmac_stopped;            /* +0x244: wifi_is_started() (^ 1), ieee80211_set_hmac_stop() */
    uint8_t hw_vif_mask;             /* +0x245: bit (1 << vif) per wifi_hw_start(vif); cleared by wifi_hw_stop() */
    uint8_t rf_phy_mask;             /* +0x246: wifi_rf_phy_{enable,disable}() reason bitmask */
    uint8_t ampdu_age_timer_running; /* +0x247: ieee80211_ampdu_{start,stop}_age_timer() */
    uint8_t ampdu_age_timer_vif_mask;/* +0x248: ieee80211_ht_{attach,deattach}() active VIF bitmask */
    uint8_t reserved_249[0x24c - 0x249];
    uint8_t ampdu_age_timer[20];     /* +0x24c: ETSTimer armed by ieee80211_ampdu_start_age_timer() */
    uint8_t use_supp_pmk_cache;      /* +0x260: esp_wifi_use_supp_pmk_cache() */
    uint8_t reserved_261[0x264 - 0x261];
    uint32_t rssi_threshold;         /* +0x264: wifi_set_rssi_threshold() */
    uint32_t mgmt_frame_type_mask;   /* +0x268: esp_wifi_register_mgmt_frame_internal(type, ...); bit per mgmt subtype */
    uint32_t mgmt_frame_subtype_mask; /* +0x26c: esp_wifi_register_mgmt_frame_internal(..., subtype); bit per action category */
    uint16_t spp_attr[2];            /* +0x270: esp_wifi_get_spp_attrubute_internal() */
    void *wapi_cb;                   /* +0x274: ieee80211_register_wapi_cb() */
    union {
        uint8_t reserved_278[0x27c - 0x278];
        uint8_t send_reassoc;        /* +0x278: ieee80211_send_mgmt() sends the next association request as a reassociation request and clears it; ieee80211_auth_construct() sets it when it appends the cached STA-auth (FT) body */
    };
    void *appie_ext[4];              /* +0x27c: ieee80211_set_appie() types 11..14 (type 11 also sets beacon_update_pending) */
    uint8_t appie_ext_direct[4];     /* +0x28c: ieee80211_set_appie(): appie_ext[n] points at caller storage */
    union { uint16_t sae_pwe_flags; struct { uint8_t sae_h2e; uint8_t sae_pk; }; }; /* +0x290: cleared as one halfword by update_ic_params_using_bss() */
    uint8_t transition_disable[2];   /* +0x292: set together by esp_wifi_enable_sae_pk_only_mode_internal() */
    uint8_t *aux_vif;                /* +0x294: third interface; ampdu_tx_stop() and the ADDBA response handler treat it like ap_vif */
    uint8_t dynamic_cs_enabled;      /* +0x298: wifi_set_dynamic_cs_process(); read by reset_cs_thres() */
    uint8_t sta_owe_trans_disabled;  /* +0x299: set by esp_wifi_sta_disable_owe_trans_internal() */
    uint8_t ap_phybw[2];             /* +0x29a: SoftAP bandwidth, [0]=2.4 GHz from nvs ap_phybw (wifi_create_softap) */
    uint16_t ap_group_mgmt_cipher;   /* +0x29c: esp_wifi_ap_set_group_mgmt_cipher_internal(), internal cipher */
    uint8_t sta_phybw[2];            /* +0x29e: STA bandwidth, [0]=2.4 GHz from nvs sta_phybw (wifi_create_sta) */
    uint8_t sigma_mode;              /* +0x2a0: esp_wifi_set_sigma_internal() */
    uint8_t band_mode;               /* +0x2a1: copy of g_wifi_nvs->band_mode (chm_init, wifi_set_band_mode_process) */
    uint8_t ap_phymode[2];           /* +0x2a2: SoftAP protocol per band, [0]=2.4 GHz, [1]=5 GHz (wifi_create_softap) */
    uint8_t sta_phymode[2];          /* +0x2a4: STA protocol per band, [0]=2.4 GHz, [1]=5 GHz (wifi_create_sta) */
    uint8_t reserved_2a6[0x2a8 - 0x2a6];
    void *vnd_lora_ie[2];            /* +0x2a8: esp_wifi_vnd_lora_{enable,disable}() (0=STA, 1=AP) */
    uint8_t rx_policy;               /* +0x2b0: last mode passed to wifi_set_rx_policy(), which stores it; roc_op_end() restores the pre-ROC mode when it is 13 (off channel) */
    uint8_t reserved_2b1[0x2b4 - 0x2b1];
    void *vnd_ie_cb_with_ret;        /* +0x2b4: wifi_set_vnd_ie_cb_with_ret_process() */
    void *vnd_ie_cb_with_ret_ctx;    /* +0x2b8: wifi_set_vnd_ie_cb_with_ret_process() */
    uint8_t rmac_timer[20];          /* +0x2bc: ETSTimer armed by wifi_set_rmac_timer() (hours * 3600000 ms) */
    uint8_t rmac_cache_mac[5][6];    /* +0x2d0: per-saved-AP random STA MAC (wifi_connect_process: "Reusing rmac for SSID at slot %d") */
    uint8_t rmac_cache_valid[5];     /* +0x2ee: rmac_cache_mac[n] is valid */
    uint8_t rmac_reset_pending;      /* +0x2f3: esp_sta_reset_rmac_process(): "defer MAC reset and set pending flag" */
    uint8_t sta_dpp_configured;      /* +0x2f4: esp_wifi_sta_notify_dpp_config_set_internal() */
    uint8_t scan_flags;              /* +0x2f5: NET80211_IC_SCAN_F_* scan ordering/OWE transition state */
    uint8_t owe_transition_state;    /* +0x2f6: bit 0 open BSS seen, bit 1 OWE BSS seen; cleared with scan state */
    uint8_t reserved_2f7;
};

#define NET80211_IC_SCAN_F_PREFERRED_OWE_CHANNEL 0x01u
#define NET80211_IC_SCAN_F_OWE_CHANNEL_INSERTED  0x02u
#define NET80211_IC_SCAN_F_OWE_CHANNEL_VISITED   0x04u

_Static_assert(sizeof(struct net80211_ant_config) == 16, "wifi_ant_config_t is 16 bytes");
_Static_assert(offsetof(struct net80211_ant_config, tx_ant_mode) == 0x8, "tx_ant_mode");
_Static_assert(sizeof(struct net80211_sta_security) == 12, "BSS node +668 profile is 12 bytes");
_Static_assert(offsetof(struct net80211_sta_security, authmode) == 1, "authmode");
_Static_assert(offsetof(struct net80211_sta_security, pmf_config) == 0x8, "pmf_config");
_Static_assert(offsetof(struct net80211_sta_security, mgmt_group_cipher) == 0xa, "mgmt_group_cipher");
_Static_assert(offsetof(struct net80211_sta_security, sae_seq) == 0xb, "sae_seq");
_Static_assert(offsetof(struct ieee80211com, cnx_mgr) == 0x0, "cnx_mgr");
_Static_assert(offsetof(struct ieee80211com, scan) == 0x4, "scan");
_Static_assert(offsetof(struct ieee80211com, sta_vif) == 0x10, "sta_vif");
_Static_assert(offsetof(struct ieee80211com, ap_vif) == 0x14, "ap_vif");
_Static_assert(offsetof(struct ieee80211com, flags) == 0x1c, "flags");
_Static_assert(offsetof(struct ieee80211com, appie) == 0x28, "appie");
_Static_assert(offsetof(struct ieee80211com, appie_direct) == 0x54, "appie_direct");
_Static_assert(offsetof(struct ieee80211com, mesh_enabled) == 0x74, "mesh_enabled");
_Static_assert(offsetof(struct ieee80211com, user_ie) == 0x88, "user_ie");
_Static_assert(offsetof(struct ieee80211com, user_ie_mfr_recv_cb) == 0x9c, "user_ie_mfr_recv_cb");
_Static_assert(offsetof(struct ieee80211com, vnd_ie) == 0xa0, "vnd_ie");
_Static_assert(offsetof(struct ieee80211com, vnd_ie_cb) == 0xc8, "vnd_ie_cb");
_Static_assert(offsetof(struct ieee80211com, vnd_ie_cb_ctx) == 0xcc, "vnd_ie_cb_ctx");
_Static_assert(offsetof(struct ieee80211com, scan_ap_list) == 0x130, "scan_ap_list");
_Static_assert(offsetof(struct ieee80211com, keys) == 0x140, "keys");
_Static_assert(offsetof(struct ieee80211com, aid_bitmap) == 0x1ac, "aid_bitmap");
_Static_assert(offsetof(struct ieee80211com, pending_tx_head) == 0x1a4, "pending_tx_head");
_Static_assert(offsetof(struct ieee80211com, pending_tx_tail) == 0x1a8, "pending_tx_tail");
_Static_assert(offsetof(struct ieee80211com, tim_bitctl) == 0x1ae, "tim_bitctl");
_Static_assert(offsetof(struct ieee80211com, tim_bitmap) == 0x1af, "tim_bitmap");
_Static_assert(offsetof(struct ieee80211com, wpa_cb) == 0x1b4, "wpa_cb");
_Static_assert(offsetof(struct ieee80211com, wps_cb) == 0x1bc, "wps_cb");
_Static_assert(offsetof(struct ieee80211com, raw_80211_tx_cb) == 0x1c0, "raw_80211_tx_cb");
_Static_assert(offsetof(struct ieee80211com, locp_recv_cb) == 0x1c4, "locp_recv_cb");
_Static_assert(offsetof(struct ieee80211com, mt_key_mask) == 0x1c8, "mt_key_mask");
_Static_assert(offsetof(struct ieee80211com, espnow_init_flag) == 0x1d0, "espnow_init_flag");
_Static_assert(offsetof(struct ieee80211com, rx_ba_index_used) == 0x1d6, "rx_ba_index_used");
_Static_assert(offsetof(struct ieee80211com, no_11b_rate) == 0x1d4, "no_11b_rate");
_Static_assert(offsetof(struct ieee80211com, csa_new_chan) == 0x1e4, "csa_new_chan");
_Static_assert(offsetof(struct ieee80211com, csa_new_secondary) == 0x1e5, "csa_new_secondary");
_Static_assert(offsetof(struct ieee80211com, active_node_count) == 0x1e6, "active_node_count");
_Static_assert(offsetof(struct ieee80211com, csa_in_progress) == 0x1e7, "csa_in_progress");
_Static_assert(offsetof(struct ieee80211com, csa_count) == 0x1e8, "csa_count");
_Static_assert(offsetof(struct ieee80211com, init_state) == 0x1e9, "init_state");
_Static_assert(offsetof(struct ieee80211com, ic_ready) == 0x1ea, "ic_ready");
_Static_assert(offsetof(struct ieee80211com, promiscuous) == 0x1eb, "promiscuous");
_Static_assert(offsetof(struct ieee80211com, sta_wep_key) == 0x1ec, "sta_wep_key");
_Static_assert(offsetof(struct ieee80211com, sta_security) == 0x1fc, "sta_security");
_Static_assert(offsetof(struct ieee80211com, ap_mac) == 0x208, "ap_mac");
_Static_assert(offsetof(struct ieee80211com, sta_mac) == 0x20e, "sta_mac");
_Static_assert(offsetof(struct ieee80211com, beacon_update_pending) == 0x214, "beacon_update_pending");
_Static_assert(offsetof(struct ieee80211com, storage) == 0x215, "storage");
_Static_assert(offsetof(struct ieee80211com, connect_led_enabled) == 0x218,
               "connect_led_enabled");
_Static_assert(offsetof(struct ieee80211com, connect_led_state) == 0x21a,
               "connect_led_state");
_Static_assert(offsetof(struct ieee80211com, sta_ip_set) == 0x21b, "sta_ip_set");
_Static_assert(offsetof(struct ieee80211com, ant_config) == 0x228, "ant_config");
_Static_assert(offsetof(struct ieee80211com, ht2040_flags) == 0x23c, "ht2040_flags");
_Static_assert(offsetof(struct ieee80211com, hmac_stopped) == 0x244, "hmac_stopped");
_Static_assert(offsetof(struct ieee80211com, hw_vif_mask) == 0x245, "hw_vif_mask");
_Static_assert(offsetof(struct ieee80211com, rf_phy_mask) == 0x246, "rf_phy_mask");
_Static_assert(offsetof(struct ieee80211com, ampdu_age_timer_running) == 0x247, "ampdu_age_timer_running");
_Static_assert(offsetof(struct ieee80211com, ampdu_age_timer_vif_mask) == 0x248, "ampdu_age_timer_vif_mask");
_Static_assert(offsetof(struct ieee80211com, ampdu_age_timer) == 0x24c, "ampdu_age_timer");
_Static_assert(offsetof(struct ieee80211com, use_supp_pmk_cache) == 0x260, "use_supp_pmk_cache");
_Static_assert(offsetof(struct ieee80211com, rssi_threshold) == 0x264, "rssi_threshold");
_Static_assert(offsetof(struct ieee80211com, mgmt_frame_type_mask) == 0x268, "mgmt_frame_type_mask");
_Static_assert(offsetof(struct ieee80211com, mgmt_frame_subtype_mask) == 0x26c, "mgmt_frame_subtype_mask");
_Static_assert(offsetof(struct ieee80211com, spp_attr) == 0x270, "spp_attr");
_Static_assert(offsetof(struct ieee80211com, wapi_cb) == 0x274, "wapi_cb");
_Static_assert(offsetof(struct ieee80211com, appie_ext) == 0x27c, "appie_ext");
_Static_assert(offsetof(struct ieee80211com, send_reassoc) == 0x278, "send_reassoc");
_Static_assert(offsetof(struct ieee80211com, appie_ext_direct) == 0x28c, "appie_ext_direct");
_Static_assert(offsetof(struct ieee80211com, sae_h2e) == 0x290, "sae_h2e");
_Static_assert(offsetof(struct ieee80211com, sae_pk) == 0x291, "sae_pk");
_Static_assert(offsetof(struct ieee80211com, transition_disable) == 0x292, "transition_disable");
_Static_assert(offsetof(struct ieee80211com, aux_vif) == 0x294, "aux_vif");
_Static_assert(offsetof(struct ieee80211com, dynamic_cs_enabled) == 0x298, "dynamic_cs_enabled");
_Static_assert(offsetof(struct ieee80211com, sta_owe_trans_disabled) == 0x299, "sta_owe_trans_disabled");
_Static_assert(offsetof(struct ieee80211com, ap_phybw) == 0x29a, "ap_phybw");
_Static_assert(offsetof(struct ieee80211com, ap_group_mgmt_cipher) == 0x29c, "ap_group_mgmt_cipher");
_Static_assert(offsetof(struct ieee80211com, sta_phybw) == 0x29e, "sta_phybw");
_Static_assert(offsetof(struct ieee80211com, sigma_mode) == 0x2a0, "sigma_mode");
_Static_assert(offsetof(struct ieee80211com, band_mode) == 0x2a1, "band_mode");
_Static_assert(offsetof(struct ieee80211com, ap_phymode) == 0x2a2, "ap_phymode");
_Static_assert(offsetof(struct ieee80211com, sta_phymode) == 0x2a4, "sta_phymode");
_Static_assert(offsetof(struct ieee80211com, vnd_lora_ie) == 0x2a8, "vnd_lora_ie");
_Static_assert(offsetof(struct ieee80211com, vnd_ie_cb_with_ret) == 0x2b4, "vnd_ie_cb_with_ret");
_Static_assert(offsetof(struct ieee80211com, vnd_ie_cb_with_ret_ctx) == 0x2b8, "vnd_ie_cb_with_ret_ctx");
_Static_assert(offsetof(struct ieee80211com, rmac_timer) == 0x2bc, "rmac_timer");
_Static_assert(offsetof(struct ieee80211com, rmac_cache_mac) == 0x2d0, "rmac_cache_mac");
_Static_assert(offsetof(struct ieee80211com, rmac_cache_valid) == 0x2ee, "rmac_cache_valid");
_Static_assert(offsetof(struct ieee80211com, rmac_reset_pending) == 0x2f3, "rmac_reset_pending");
_Static_assert(offsetof(struct ieee80211com, sta_dpp_configured) == 0x2f4, "sta_dpp_configured");
_Static_assert(offsetof(struct ieee80211com, scan_flags) == 0x2f5, "scan_flags");
_Static_assert(offsetof(struct ieee80211com, owe_transition_state) == 0x2f6,
               "owe_transition_state");
_Static_assert(offsetof(struct ieee80211com, rx_policy) == 0x2b0, "rx_policy");
_Static_assert(sizeof(struct ieee80211com) == 0x2f8, "retail .bss.g_ic size");

extern struct ieee80211com g_ic;

/* Byte view for bodies whose retail instruction schedule depends on explicit
 * address arithmetic.  The member name still supplies and pins the offset. */
extern uint8_t net80211_ic_bytes[sizeof(struct ieee80211com)]
    __asm__("g_ic");
#define NET80211_IC_BYTES net80211_ic_bytes
#define NET80211_IC_OFFSET(member) offsetof(struct ieee80211com, member)

#endif
