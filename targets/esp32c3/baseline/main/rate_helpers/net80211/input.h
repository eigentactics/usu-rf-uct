/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Declarations shared by the ieee80211_input.o security-element parsers
 * (ieee80211_parse_rsn(), ieee80211_parse_wpa()).
 *
 * Both fill in the scan profile: the BSS candidate that scan_profile_check()
 * builds and passes as a byte pointer. Its layout belongs to the scan code,
 * so only the offsets these parsers touch are named here, each with the
 * evidence for its meaning.
 */
#ifndef NET80211_INPUT_H
#define NET80211_INPUT_H

#include <stddef.h>
#include <stdint.h>

/*
 * Parsed beacon/probe-response profile filled by ieee80211_parse_beacon().
 * Addresses stay uint32_t because this is the pinned RV32 ABI, including in
 * host-side layout checks.
 */
struct net80211_scan_profile {
    uint32_t sender;                 /* +0x00: transmitter address */
    uint8_t channel;                 /* +0x04: DS/HT primary channel */
    uint8_t rx_channel;              /* +0x05: channel from RX metadata */
    uint16_t capinfo;                /* +0x06: beacon capability word */
    uint16_t erp_info;               /* +0x08: 0x100 | ERP byte when present */
    uint16_t beacon_interval;        /* +0x0a */
    uint8_t tim_offset;              /* +0x0c: TIM offset in the frame */
    uint8_t reserved_00d[3];
    uint32_t ie_start;               /* +0x10: first information element */
    uint32_t ie_length;              /* +0x14: bytes from fixed body onward */
    uint32_t tim_ie;                 /* +0x18: element 5 */
    uint32_t timestamp;              /* +0x1c: eight-byte beacon timestamp */
    uint32_t country_ie;             /* +0x20: element 7 */
    uint32_t ssid_ie;                /* +0x24: first element 0 */
    uint32_t rates_ie;               /* +0x28: element 1 */
    uint32_t xrates_ie;              /* +0x2c: element 50 */
    uint32_t reserved_030;
    uint32_t wpa_ie;                 /* +0x34: RV32 address of the WPA element */
    uint32_t wapi_ie;                /* +0x38: element 68 */
    uint32_t rsn_ie;                 /* +0x3c: element 48 */
    uint32_t wme_ie;                 /* +0x40: vendor WME parameter IE */
    uint32_t htcap_ie;               /* +0x44: element 45 or vendor HT-cap IE */
    uint32_t htinfo_ie;              /* +0x48: element 61 or vendor HT-info IE */
    uint32_t csa_ie;                 /* +0x4c: element 37 */
    uint32_t wps_ie;                 /* +0x50: vendor WPS IE */
    uint32_t mesh_ie;                /* +0x54: mesh classifier output */
    uint32_t mesh_ie_088;            /* +0x58: mesh classifier output */
    uint32_t mesh_ie_092;            /* +0x5c: mesh classifier output */
    uint32_t mesh_ie_096;            /* +0x60: mesh classifier output */
    uint32_t mesh_ie_100;            /* +0x64: mesh classifier output */
    uint32_t mesh_ie_104;            /* +0x68: mesh classifier output */
    uint32_t mesh_ie_108;            /* +0x6c: mesh classifier output */
    uint8_t vendor_0734fe18;         /* +0x70: matching vendor element seen */
    uint8_t reserved_071;
    uint16_t parsed_114;             /* +0x72: copied to scan result */
    uint32_t obss_scan_ie;           /* +0x74: element 74, OBSS Scan Parameters */
    uint32_t ext_cap_ie;             /* +0x78: element 127 */
    uint8_t authmode;                /* +0x7c: public wifi_auth_mode_t */
    uint8_t spp_amsdu_capable;       /* +0x7d: RSN Capabilities bit 10 */
    uint8_t spp_amsdu_required;      /* +0x7e: RSN Capabilities bit 11 */
    uint8_t reserved_07f;
    uint32_t owe_transition_ie;      /* +0x80: vendor OWE transition IE */
    uint32_t rsnxe_ie;               /* +0x84: element 244 */
    uint8_t incompatible;            /* +0x88: copied to g_authmode_incompatible */
    uint8_t reserved_089[3];
    uint32_t akm;                    /* +0x8c: mask from ieee80211_parse_rsn() */
    int32_t rssi;                    /* +0x90: caller-supplied receive RSSI */
    uint8_t lr_info[4];              /* +0x94: vendor payload copied from +7 */
    uint32_t rsn_override_ie;        /* +0x98: vendor RSNE Override IE */
    uint32_t rsn_override_2_ie;      /* +0x9c: companion override element */
};

enum {
    NET80211_PROFILE_WPA_IE = 52,      /* WPA element pointer (32-bit, unaligned): "will try fallback with WPA IE" */
    NET80211_PROFILE_AUTHMODE = 124,   /* wifi_auth_mode_t; "downgrading WPA2-PSK to WPA-PSK" turns 3 into 2 */
    NET80211_PROFILE_SPP_AMSDU_CAPABLE = 125,  /* RSN Capabilities bit 10 */
    NET80211_PROFILE_SPP_AMSDU_REQUIRED = 126, /* RSN Capabilities bit 11 */
    NET80211_PROFILE_INCOMPATIBLE = 136, /* scan_profile_check() copies it to g_authmode_incompatible */
    NET80211_PROFILE_AKM = 140,        /* AKM mask from ieee80211_parse_rsn() (32-bit, unaligned) */
};

_Static_assert(offsetof(struct net80211_scan_profile, wpa_ie) == NET80211_PROFILE_WPA_IE,
               "profile WPA IE");
_Static_assert(offsetof(struct net80211_scan_profile, authmode) == NET80211_PROFILE_AUTHMODE,
               "profile authmode");
_Static_assert(offsetof(struct net80211_scan_profile, spp_amsdu_capable) == NET80211_PROFILE_SPP_AMSDU_CAPABLE,
               "profile SPP capable");
_Static_assert(offsetof(struct net80211_scan_profile, spp_amsdu_required) == NET80211_PROFILE_SPP_AMSDU_REQUIRED,
               "profile SPP required");
_Static_assert(offsetof(struct net80211_scan_profile, incompatible) == NET80211_PROFILE_INCOMPATIBLE,
               "profile incompatible");
_Static_assert(offsetof(struct net80211_scan_profile, akm) == NET80211_PROFILE_AKM,
               "profile AKM");
_Static_assert(offsetof(struct net80211_scan_profile, channel) == 4,
               "profile channel");
_Static_assert(offsetof(struct net80211_scan_profile, tim_ie) == 24,
               "profile TIM IE");
_Static_assert(offsetof(struct net80211_scan_profile, ssid_ie) == 36,
               "profile SSID IE");
_Static_assert(offsetof(struct net80211_scan_profile, rsn_ie) == 60,
               "profile RSN IE");
_Static_assert(offsetof(struct net80211_scan_profile, htcap_ie) == 68,
               "profile HT capability IE");
_Static_assert(offsetof(struct net80211_scan_profile, mesh_ie) == 84,
               "profile mesh IE");
_Static_assert(offsetof(struct net80211_scan_profile, vendor_0734fe18) == 112,
               "profile vendor flag");
_Static_assert(offsetof(struct net80211_scan_profile, owe_transition_ie) == 128,
               "profile OWE transition IE");
_Static_assert(offsetof(struct net80211_scan_profile, rssi) == 144,
               "profile RSSI");
_Static_assert(offsetof(struct net80211_scan_profile, rsn_override_ie) == 152,
               "profile RSN override IE");
_Static_assert(sizeof(struct net80211_scan_profile) == 160,
               "parsed beacon profile size");

#define NET80211_PROFILE_OFFSET(member) \
    offsetof(struct net80211_scan_profile, member)

#endif
