/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * libnet80211 transmit path (ieee80211_output.o and its encaps): the TX
 * descriptor bits, tx-done callback slots and frame constants that the
 * net80211 TX builders use. Claude's lane (TX path) maintains this header;
 * the shared buffer, node and interface layouts stay in ebuf.h, node.h and
 * vap.h (lane B), and libpp's own names for the same descriptor bits are in
 * pp/esf_buf.h and pp/lmac.h.
 *
 * Name a bit only with evidence, noted next to it.
 */
#ifndef NET80211_OUTPUT_H
#define NET80211_OUTPUT_H

#include <stdint.h>

/*
 * TX descriptor word 0 (net80211_txdesc.flags) bits set or tested by the
 * net80211 TX path. Bits that libpp also names are defined in terms of the
 * pp name (pp/esf_buf.h); include that header for them.
 */
/* Encrypt the frame (the pp-side reader is not identified yet):
   ieee80211_encap_esfbuf() sets it together with IEEE80211_FC1_PROTECTED and
   the key index when ieee80211_crypto_encap() returned a key; the management
   builders (auth, deauth, disassoc) set it for a protected frame, and
   ieee80211_mgmt_output() then sets FC1_PROTECTED and hands the frame to
   ieee80211_setup_robust_mgmtframe(), which clears the bit again, or clears
   it itself for a group-addressed BIP frame. Before ieee80211_output_raw_process()
   the same bit means NET80211_TXDESC_RAW_SYS_SEQ instead. */
#define NET80211_TXDESC_ENCRYPT  0x00000001u
/* The same bit on an ESF_TXDESC_RAW frame, as a request inside net80211:
   esp_wifi_80211_tx() sets it for en_sys_seq, and
   ieee80211_output_raw_process() clears it before the frame reaches pp and
   writes the sequence number into the frame itself. */
#define NET80211_TXDESC_RAW_SYS_SEQ 0x00000001u
/* An EAPOL or WAPI (WAI) frame: ieee80211_output_process() sets it for
   EtherType 0x888e/0x88b4 and ieee80211_encap_esfbuf() then encrypts it only
   once the node's key exchange is done (security_protocol WPA). */
#define NET80211_TXDESC_EAPOL    0x00000004u
/* An A-MSDU: ieee80211_encap_amsdu() builds it; ieee80211_encap_esfbuf()
   leaves the subframe headers alone and sets the QoS Control A-MSDU Present
   bit, ieee80211_output_process() and ieee80211_classify() skip the
   EtherType checks. */
#define NET80211_TXDESC_AMSDU    0x00008000u
/* Bit 25: with ESF_TXDESC_GROUP_ADDR it keeps ieee80211_encap_esfbuf() from
   starting or using a block-ack session. Not otherwise identified. */
#define NET80211_TXDESC_BIT25    0x02000000u

/* ebuf flags (net80211_ebuf +0x1c) bit 16: a mesh frame.
   ieee80211_output_do() sets it for tx_mode 1 while mesh is enabled,
   ieee80211_copy_eb_header() copies it, and ieee80211_encap_esfbuf() and
   ieee80211_amsdu_adjust_head() then put the ESP-WIFI-MESH OUI in the SNAP
   header. The low half of the same word holds the sequence number that
   ieee80211_encap_esfbuf() assigns. */
#define NET80211_EBUF_F_MESH     0x00010000u

/* TX descriptor control word (net80211_txdesc +0x10; pp word4) bits 15:12:
   ieee80211_set_tx_desc() stores the destination node's antenna
   (net80211_node.ant) there. */
#define NET80211_TXDESC_CTRL_ANT_SHIFT 12
#define NET80211_TXDESC_CTRL_ANT_MASK  0x0000f000u

/*
 * tx_cb[] slots (pp/pp.h struct pp_txrx, PP_TX_CB_NUM), by the
 * ic_register_tx_cb()/ppRegisterTxCallback() call that fills each, and the
 * TX descriptor cb_mask bit (net80211_txdesc +0x14) that selects it.
 */
enum net80211_tx_cb {
    NET80211_TX_CB_PROBE_RC = 0,        /* cnx_probe_rc_tx_cb (ieee80211_cnx_attach) */
    NET80211_TX_CB_MGMT = 2,            /* ieee80211_tx_mgt_cb (ieee80211_proto_attach) */
    NET80211_TX_CB_EAPOL = 3,           /* sta_eapol_txdone_cb (wifi_sta_reg_eapol_txdone_cb) */
    NET80211_TX_CB_BEACON = 4,          /* ieee80211_hostapd_beacon_txcb (ieee80211_hostap_attach) */
    NET80211_TX_CB_PM_SLEEP_NULL = 5,   /* pm_send_sleep_null_cb (pm_attach) */
    NET80211_TX_CB_PM_WAKE_NULL = 6,    /* pm_send_wake_null_cb (pm_attach) */
    NET80211_TX_CB_MT = 7,              /* mt_send_cb (mt_init) */
    NET80211_TX_CB_FREEDOM = 8,         /* ieee80211_freedom_inside_cb (ieee80211_freedom_init) */
    NET80211_TX_CB_MESH = 10,           /* mesh tx_cb (ieee80211_mesh_quick_init) */
    NET80211_TX_CB_HOSTAP_DATA = 11,    /* ieee80211_hostapd_data_txcb (ieee80211_mesh_quick_init) */
    NET80211_TX_CB_HOSTAP_PS = 12,      /* ieee80211_hostapd_ps_txcb (ieee80211_hostap_attach) */
    NET80211_TX_CB_ADDBA_RESP = 13,     /* addba_response_txcb (ieee80211_ht_attach) */
    NET80211_TX_CB_FTM_MEASUREMENT = 14, /* ieee80211_ftm_measurement_txcb (ieee80211_ftm_attach) */
    NET80211_TX_CB_FTM_REQUEST = 15,    /* ieee80211_ftm_request_txcb (ieee80211_ftm_attach) */
    NET80211_TX_CB_WAPI = 16,           /* wapi_txcb (wapi_set_assoc_wapi_ie) */
};

#define NET80211_TX_CB_BIT(slot) (1u << (slot))

/* EtherTypes as host values of the big-endian wire field (frame.h has the
   little-endian loads). */
#define NET80211_ETHERTYPE_EAPOL 0x888eu
#define NET80211_ETHERTYPE_WAI   0x88b4u   /* WAPI authentication */
/* Little-endian loads of the wire field, as ieee80211_classify() compares
   them (frame.h has EAPOL/WAPI). */
#define NET80211_ETHERTYPE_IP_LE   0x0008u
#define NET80211_ETHERTYPE_ARP_LE  0x0608u
#define NET80211_ETHERTYPE_IPV6_LE 0xdd86u

/* 802.2 LLC/SNAP header ahead of the EtherType of an encapsulated MSDU. */
#define NET80211_LLC_SNAP_LEN 8u
#define NET80211_LLC_DSAP_SNAP 0xaau
#define NET80211_LLC_CTRL_UI   0x03u

/* Largest A-MSDU, subframe headers included, that ieee80211_amsdu_send_check()
   and ieee80211_amsdu_length_check() let ieee80211_encap_amsdu() build. */
#define NET80211_AMSDU_MAX_LEN 1550u

/* QoS Control field, first byte (IEEE 802.11-2020 9.2.4.5). */
#define IEEE80211_QOS_TID_MASK      0x0fu
#define IEEE80211_QOS_ACKPOLICY_NOACK 0x20u
#define IEEE80211_QOS_AMSDU_PRESENT 0x80u
#define IEEE80211_QOS_CTRL_LEN      2u

#define IEEE80211_SEQ_SEQ_SHIFT 4

/* Null data frames (ieee80211_send_nulldata, ieee80211_encap_null_data):
   fc0 0x48, with IEEE80211_FC1_PWR_MGT (frame.h) in fc1 for a sleep null. */
#define IEEE80211_FC0_SUBTYPE_NULL 0x40u

/* Management frame builders */

#include <stddef.h>

/*
 * Positions inside a SoftAP beacon that ieee80211_beacon_construct()
 * records (it clears all 52 bytes first), for later in-place updates; named
 * after FreeBSD's struct ieee80211_beacon_offsets, which records the same
 * things. Only the fields beacon_construct writes are named.
 */
struct net80211_beacon_offsets {
    uint8_t reserved_00[4];
    uint8_t *caps;                   /* +0x04: Capability Information field */
    uint8_t reserved_08[4];
    uint8_t *tim;                    /* +0x0c: TIM element (SoftAP only) */
    uint8_t reserved_10[4];
    uint8_t *tim_trailer;            /* +0x14: first byte after the TIM (the CSA element goes here) */
    uint16_t tim_len;                /* +0x18: TIM partial bitmap length, 1 when built */
    uint16_t tim_trailer_len;        /* +0x1a: bytes from tim_trailer to the end of the body */
    uint8_t *erp;                    /* +0x1c: ERP element (11b/g and 11b/g/n) */
    uint8_t *htinfo;                 /* +0x20: HT Operation element (11b/g/n) */
    uint8_t reserved_24[0x34 - 0x24];
};

_Static_assert(offsetof(struct net80211_beacon_offsets, caps) == 0x04, "bo caps");
_Static_assert(offsetof(struct net80211_beacon_offsets, tim) == 0x0c, "bo tim");
_Static_assert(offsetof(struct net80211_beacon_offsets, tim_trailer) == 0x14, "bo tim_trailer");
_Static_assert(offsetof(struct net80211_beacon_offsets, tim_len) == 0x18, "bo tim_len");
_Static_assert(offsetof(struct net80211_beacon_offsets, tim_trailer_len) == 0x1a, "bo tim_trailer_len");
_Static_assert(offsetof(struct net80211_beacon_offsets, erp) == 0x1c, "bo erp");
_Static_assert(offsetof(struct net80211_beacon_offsets, htinfo) == 0x20, "bo htinfo");
_Static_assert(sizeof(struct net80211_beacon_offsets) == 52, "memset(offsets, 0, 52)");

/* Index of ieee80211com.appie[] (ic.h): ESP-IDF wifi_appie_t
   (components/wpa_supplicant/esp_supplicant/src/esp_wifi_driver.h), which
   the supplicant passes to esp_wifi_set_appie_internal(). */
enum net80211_appie {
    NET80211_APPIE_PROBEREQ = 0,
    NET80211_APPIE_ASSOC_REQ = 1,
    NET80211_APPIE_ASSOC_RESP = 2,
    NET80211_APPIE_WPA = 3,
    NET80211_APPIE_RSN = 4,
    NET80211_APPIE_WPS_PR = 5,
    NET80211_APPIE_WPS_AR = 6,
    NET80211_APPIE_MESH_QUICK = 7,
    NET80211_APPIE_FREQ_ERROR = 8,
    NET80211_APPIE_ESP_MANUFACTOR = 9,
    NET80211_APPIE_COUNTRY = 10,
};

/* Byte offset of g_ic.appie[i] (needs net80211/ic.h). */
#define NET80211_IC_APPIE(i) \
    (offsetof(struct ieee80211com, appie) + (size_t)(i) * sizeof(void *))

/* ESP-IDF wifi_vendor_ie_type_t (esp_wifi_types_generic.h): the frame type
   argument of ieee80211_vnd_ie_set/_size and ieee80211_vnd_lora_ie_set/_size,
   and the index of ieee80211com.user_ie[]. */
enum net80211_vnd_ie_type {
    NET80211_VND_IE_TYPE_BEACON = 0,
    NET80211_VND_IE_TYPE_PROBE_REQ = 1,
    NET80211_VND_IE_TYPE_PROBE_RESP = 2,
    NET80211_VND_IE_TYPE_ASSOC_REQ = 3,
    NET80211_VND_IE_TYPE_ASSOC_RESP = 4,
};

/* Byte offset of g_ic.user_ie[type] (needs net80211/ic.h). */
#define NET80211_IC_USER_IE(type) \
    (offsetof(struct ieee80211com, user_ie) + (size_t)(type) * sizeof(void *))

/* The frames a SoftAP sends (beacon, probe response, association
   response), one bit per wifi_vendor_ie_type_t: ieee80211_vnd_lora_ie_set()
   and _size() use the SoftAP LoRa IE (g_ic.vnd_lora_ie[1]) for them. */
#define NET80211_VND_IE_AP_FRAMES                     \
    ((1u << NET80211_VND_IE_TYPE_BEACON) |            \
     (1u << NET80211_VND_IE_TYPE_PROBE_RESP) |        \
     (1u << NET80211_VND_IE_TYPE_ASSOC_RESP))

/* Encaps and TX callbacks */

#include <stddef.h>

/*
 * esp_wifi_config_80211_tx()'s argument: ESP-IDF wifi_tx_rate_config_t
 * (components/esp_wifi/include/esp_wifi_types_generic.h), which the
 * standalone verifiers cannot include. Bools are one byte on RV32.
 */
struct net80211_tx_rate_config {
    uint32_t phymode;                /* +0x0: wifi_phy_mode_t */
    uint32_t rate;                   /* +0x4: wifi_phy_rate_t */
    uint8_t ersu;                    /* +0x8 */
    uint8_t dcm;                     /* +0x9 */
};

_Static_assert(offsetof(struct net80211_tx_rate_config, rate) == 0x4, "tx rate config rate");
_Static_assert(offsetof(struct net80211_tx_rate_config, ersu) == 0x8, "tx rate config ersu");
_Static_assert(offsetof(struct net80211_tx_rate_config, dcm) == 0x9, "tx rate config dcm");

/* wifi_phy_mode_t / wifi_phy_rate_t values beyond net80211/wifi_defs.h,
   same spellings and values as ESP-IDF (identical redefinition is benign). */
#define WIFI_PHY_MODE_HE20          6
#define WIFI_PHY_MODE_VHT20         7
#define WIFI_PHY_RATE_LORA_250K     0x29
#define WIFI_PHY_RATE_LORA_500K     0x2A

#endif
