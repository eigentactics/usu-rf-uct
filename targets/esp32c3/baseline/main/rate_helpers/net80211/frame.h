/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Common 802.11 header offsets used by ordinary RX and TX paths. */
#ifndef NET80211_FRAME_H
#define NET80211_FRAME_H

#include <stddef.h>
#include <stdint.h>

struct net80211_frame {
    uint8_t fc0;
    uint8_t fc1;
    uint16_t duration;
    uint8_t addr1[6];
    uint8_t addr2[6];
    uint8_t addr3[6];
    uint16_t seq_ctrl;
};

/* Fixed body before the information elements in a beacon/probe response. */
struct net80211_beacon_body {
    uint8_t timestamp[8];
    uint16_t beacon_interval;
    uint16_t capinfo;
};

/* Fixed body before the information elements in an association response. */
struct net80211_assoc_resp_body {
    uint16_t capinfo;
    uint16_t status;
    uint16_t assoc_id;
};

struct net80211_auth_body {
    uint16_t algorithm;
    uint16_t sequence;
    uint16_t status;
};

struct net80211_csa_ie {
    uint8_t id;
    uint8_t length;
    uint8_t switch_mode;
    uint8_t new_channel;
    uint8_t count;
};

struct net80211_bss_max_idle_ie {
    uint8_t id;
    uint8_t length;
    uint8_t period[2];
    uint8_t options;
};

struct net80211_assoc_req_body {
    uint16_t capinfo;
    uint16_t listen_interval;
};

struct net80211_reassoc_req_body {
    struct net80211_assoc_req_body assoc;
    uint8_t current_ap[6];
};

struct net80211_ether_header {
    uint8_t dst[6];
    uint8_t src[6];
    uint16_t type;
};

struct net80211_bar_frame {
    uint8_t fc0;
    uint8_t fc1;
    uint16_t duration;
    uint8_t ra[6];
    uint8_t ta[6];
    uint16_t control;
    uint16_t seq_ctrl;
};

/* EtherTypes after the two wire bytes are loaded little-endian. */
#define NET80211_ETHERTYPE_EAPOL_LE 0x8e88u
#define NET80211_ETHERTYPE_WAPI_LE  0xb488u

#define IEEE80211_FC0_TYPE_MGT   0x00u
#define IEEE80211_FC0_TYPE_CTL   0x04u
#define IEEE80211_FC0_TYPE_DATA  0x08u
#define IEEE80211_FC0_TYPE_MASK  0x0cu
#define IEEE80211_FC0_VERSION_MASK 0x03u
#define IEEE80211_FC0_SUBTYPE_MASK 0xf0u
#define IEEE80211_FC0_SUBTYPE_BAR  0x80u
#define IEEE80211_FC0_SUBTYPE_PS_POLL 0xa0u
#define IEEE80211_FC0_SUBTYPE_QOS_DATA 0x80u

/* Management subtypes carried in fc0. */
#define IEEE80211_FC0_SUBTYPE_ASSOC_REQ    0x00u
#define IEEE80211_FC0_SUBTYPE_ASSOC_RESP   0x10u
#define IEEE80211_FC0_SUBTYPE_REASSOC_REQ  0x20u
#define IEEE80211_FC0_SUBTYPE_REASSOC_RESP 0x30u
#define IEEE80211_FC0_SUBTYPE_PROBE_REQ    0x40u
#define IEEE80211_FC0_SUBTYPE_PROBE_RESP   0x50u
#define IEEE80211_FC0_SUBTYPE_DISASSOC     0xa0u
#define IEEE80211_FC0_SUBTYPE_AUTH         0xb0u
#define IEEE80211_FC0_SUBTYPE_DEAUTH       0xc0u
#define IEEE80211_FC0_SUBTYPE_BEACON       0x80u
#define IEEE80211_FC0_SUBTYPE_ACTION       0xd0u

#define IEEE80211_FC1_DIR_MASK   0x03u
#define IEEE80211_FC1_DIR_NODS   0x00u
#define IEEE80211_FC1_DIR_TODS   0x01u
#define IEEE80211_FC1_DIR_FROMDS 0x02u
#define IEEE80211_FC1_DIR_DSTODS 0x03u
#define IEEE80211_FC1_RETRY      0x08u
#define IEEE80211_FC1_MORE_FRAG  0x04u /* ieee80211_raw_frame_sanity_check() rejects raw frames with it */
#define IEEE80211_FC1_PWR_MGT    0x10u /* likewise ("retry/power/frag/more data bit should not set") */
#define IEEE80211_FC1_MORE_DATA  0x20u
#define IEEE80211_FC1_PROTECTED  0x40u
#define IEEE80211_FC1_ORDER      0x80u

/* Capability Information bits in beacon and association fixed bodies. */
#define IEEE80211_CAPINFO_IBSS    0x0002u
#define IEEE80211_CAPINFO_PRIVACY 0x0010u
#define IEEE80211_CAPINFO_SHORTSLOT 0x0400u
/* More Capability Information bits (IEEE 802.11-2020 9.4.1.4), set by
   ieee80211_getcapinfo(). */
#define IEEE80211_CAPINFO_ESS             0x0001u
#define IEEE80211_CAPINFO_SHORT_PREAMBLE  0x0020u
#define IEEE80211_CAPINFO_SPECTRUM_MGMT   0x0100u
#define IEEE80211_CAPINFO_RADIO_MEASUREMENT 0x1000u

/* ERP Information element (ID 42) bits. */
#define IEEE80211_ERP_NON_ERP_PRESENT 0x01u
#define IEEE80211_ERP_USE_PROTECTION  0x02u
#define IEEE80211_ERP_LONG_PREAMBLE   0x04u /* Barker_Preamble_Mode */

/* Association Response status codes used by the STA MLME. */
#define IEEE80211_STATUS_SUCCESS              0u
#define IEEE80211_STATUS_AP_UNABLE_TO_HANDLE 17u
#define IEEE80211_STATUS_BASIC_RATE_MISMATCH 18u
#define IEEE80211_STATUS_ASSOC_REJECTED_TEMP 30u
#define IEEE80211_STATUS_INVALID_PMKID       53u
#define IEEE80211_STATUS_ANTI_CLOGGING_TOKEN_REQ 76u
#define IEEE80211_STATUS_FINITE_CYCLIC_GROUP_NOT_SUPPORTED 77u
#define IEEE80211_STATUS_SAE_HASH_TO_ELEMENT 126u
#define IEEE80211_STATUS_SAE_PK              127u
#define IEEE80211_AID_MASK 0x3fffu

/* Authentication Algorithm Number values. */
#define IEEE80211_AUTH_ALG_OPEN 0u
#define IEEE80211_AUTH_ALG_SHARED 1u
#define IEEE80211_AUTH_ALG_FT   2u
#define IEEE80211_AUTH_ALG_SAE  3u

/* Information Element IDs used by beacon and association parsing. */
#define IEEE80211_ELEMID_SSID             0u
#define IEEE80211_ELEMID_RATES            1u
#define IEEE80211_ELEMID_DSPARMS          3u
#define IEEE80211_ELEMID_TIM              5u
#define IEEE80211_ELEMID_COUNTRY          7u
#define IEEE80211_ELEMID_CHALLENGE       16u
#define IEEE80211_ELEMID_CSA             37u
#define IEEE80211_ELEMID_ERP             42u
#define IEEE80211_ELEMID_HTCAP           45u
#define IEEE80211_ELEMID_RSN             48u
#define IEEE80211_ELEMID_XRATES          50u
#define IEEE80211_ELEMID_TIMEOUT         56u
#define IEEE80211_ELEMID_HTINFO          61u
#define IEEE80211_ELEMID_WAPI            68u
#define IEEE80211_ELEMID_OBSS_SCAN       74u
#define IEEE80211_ELEMID_BSS_MAX_IDLE    90u
#define IEEE80211_ELEMID_EXTCAP         127u
#define IEEE80211_ELEMID_VENDOR         221u
#define IEEE80211_ELEMID_RSNXE          244u
#define IEEE80211_ELEMID_EXTENSION      255u
#define IEEE80211_ELEM_EXT_OWE_DH        32u

#define IEEE80211_CHALLENGE_LEN          128u

/* More element IDs, used by the TX builders (IEEE 802.11-2020 Table 9-92). */
#define IEEE80211_ELEMID_SUPPCHAN        36u

/* Timeout Interval element (ID 56): ID, length 5, type, 32-bit value. */
#define IEEE80211_TIE_LEN                 7u
#define IEEE80211_TIE_ASSOC_COMEBACK      3u  /* timeout interval type */

/* Extended Capabilities bits, as (octet, mask) of the element body. */
#define IEEE80211_EXTCAP0_2040_COEX      0x01u /* octet 0 bit 0: 20/40 BSS Coexistence Management */
#define IEEE80211_EXTCAP2_BSS_TRANSITION 0x08u /* octet 2 bit 3 (bit 19) */
#define IEEE80211_EXTCAP8_FTM_RESPONDER  0x40u /* octet 8 bit 6 (bit 70) */
#define IEEE80211_EXTCAP8_FTM_INITIATOR  0x80u /* octet 8 bit 7 (bit 71) */

/* Channel Switch Announcement switch mode: no transmission until the switch. */
#define IEEE80211_CSA_MODE_QUIET 1u

_Static_assert(offsetof(struct net80211_frame, duration) == 0x02,
               "802.11 duration");
_Static_assert(offsetof(struct net80211_frame, addr1) == 0x04,
               "802.11 address 1");
_Static_assert(offsetof(struct net80211_frame, addr2) == 0x0a,
               "802.11 address 2");
_Static_assert(offsetof(struct net80211_frame, addr3) == 0x10,
               "802.11 address 3");
_Static_assert(offsetof(struct net80211_frame, seq_ctrl) == 0x16,
               "802.11 sequence control");
_Static_assert(sizeof(struct net80211_frame) == 24, "802.11 header size");
_Static_assert(offsetof(struct net80211_beacon_body, beacon_interval) == 8,
               "beacon interval");
_Static_assert(offsetof(struct net80211_beacon_body, capinfo) == 10,
               "beacon capabilities");
_Static_assert(sizeof(struct net80211_beacon_body) == 12,
               "beacon fixed body size");
_Static_assert(offsetof(struct net80211_assoc_resp_body, status) == 2,
               "association response status");
_Static_assert(offsetof(struct net80211_assoc_resp_body, assoc_id) == 4,
               "association response AID");
_Static_assert(sizeof(struct net80211_assoc_resp_body) == 6,
               "association response fixed body size");
_Static_assert(offsetof(struct net80211_auth_body, sequence) == 2,
               "authentication sequence");
_Static_assert(offsetof(struct net80211_auth_body, status) == 4,
               "authentication status");
_Static_assert(sizeof(struct net80211_auth_body) == 6,
               "authentication fixed body size");
_Static_assert(offsetof(struct net80211_csa_ie, new_channel) == 3,
               "CSA new channel");
_Static_assert(offsetof(struct net80211_csa_ie, count) == 4,
               "CSA count");
_Static_assert(sizeof(struct net80211_csa_ie) == 5, "CSA element size");
_Static_assert(offsetof(struct net80211_bss_max_idle_ie, period) == 2,
               "BSS Max Idle period");
_Static_assert(offsetof(struct net80211_bss_max_idle_ie, options) == 4,
               "BSS Max Idle options");
_Static_assert(sizeof(struct net80211_bss_max_idle_ie) == 5,
               "BSS Max Idle element size");
_Static_assert(sizeof(struct net80211_assoc_req_body) == 4,
               "association request fixed body size");
_Static_assert(offsetof(struct net80211_reassoc_req_body, current_ap) == 4,
               "reassociation current AP");
_Static_assert(sizeof(struct net80211_reassoc_req_body) == 10,
               "reassociation request fixed body size");
_Static_assert(offsetof(struct net80211_ether_header, src) == 0x06,
               "Ethernet source");
_Static_assert(offsetof(struct net80211_ether_header, type) == 0x0c,
               "Ethernet type");
_Static_assert(sizeof(struct net80211_ether_header) == 14,
               "Ethernet header size");
_Static_assert(offsetof(struct net80211_bar_frame, control) == 0x10,
               "BAR control");
_Static_assert(offsetof(struct net80211_bar_frame, seq_ctrl) == 0x12,
               "BAR sequence control");
_Static_assert(sizeof(struct net80211_bar_frame) == 20, "BAR frame size");

#endif
