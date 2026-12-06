/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * libpp.a if_hwctrl.o: the per-interface control table if_ctrl[].
 *
 * One 10-byte entry per MAC interface; ic_set_mac() rejects an index above
 * 3. The callers in libnet80211 use 0 for the station (wifi_station_start),
 * 1 for the SoftAP (wifi_softap_start) and 3 for the promiscuous sniffer
 * (wifi_set_promis_process). Field evidence is noted inline.
 *
 * Retail .bss.if_ctrl is 40 bytes (4-aligned as a whole), so the 10-byte
 * entry has only byte members. The three functions that clear both key
 * algorithms with one halfword store (ic_del_ptk_and_gtk_alg,
 * ic_disable_crypto, ic_set_key) do so through IC_IF_KEY_ALGS().
 */
#ifndef PP_IF_HWCTRL_H
#define PP_IF_HWCTRL_H

#include <stddef.h>
#include <stdint.h>

#define IC_IF_NUM 4

struct ic_if_ctrl {
    /* ic_set_mac() copies it after hal_mac_set_addr(); ic_get_addr()
       returns it; ic_set_vif(op 0) copies it from its addr argument. */
    uint8_t mac[6];
    /* ic_set_vif()'s fourth argument: every caller passes the interface
       index (0 station, 1 SoftAP, 3 sniffer). ic_is_pure_sta() is false
       for 1. */
    uint8_t type;
    /* ic_set_vif()'s fifth argument: the per-interface "disable 11b rate"
       bit of esp_wifi_config_11b_rate() (station 0x10, SoftAP 0x20 of
       g_ic byte 0x1d4). ic_set_trc() passes it to rcUpdatePhyMode(). */
    uint8_t no_11b_rate;
    /* ic_get_ptk_alg(); ic_set_key() stores its algorithm argument here
       when the key-entry index is above 3 ... */
    uint8_t ptk_alg;
    /* ... and here otherwise. ic_del_ptk_and_gtk_alg() clears both. */
    uint8_t gtk_alg;
};

_Static_assert(offsetof(struct ic_if_ctrl, type) == 6, "type");
_Static_assert(offsetof(struct ic_if_ctrl, no_11b_rate) == 7, "no_11b_rate");
_Static_assert(offsetof(struct ic_if_ctrl, ptk_alg) == 8, "ptk_alg");
_Static_assert(offsetof(struct ic_if_ctrl, gtk_alg) == 9, "gtk_alg");
_Static_assert(sizeof(struct ic_if_ctrl) == 10, "if_ctrl entry stride");
_Static_assert(_Alignof(struct ic_if_ctrl) == 1, "byte members keep the 10-byte stride");
_Static_assert(IC_IF_NUM * sizeof(struct ic_if_ctrl) == 40, "retail if_ctrl size");

extern struct ic_if_ctrl if_ctrl[IC_IF_NUM];

/*
 * The request ic_set_trc() takes (28 bytes). Its libnet80211 caller,
 * wl_cnx.o ic_set_sta(), builds it on the stack from a node; the field names
 * follow the node fields it copies and ic_set_trc()'s uses.
 */
struct ic_trc_params {
    uint8_t enable;        /* nonzero: rc_enable_trc(), else rc_disable_trc() */
    uint8_t ifx;           /* the node's interface index != 0 (0 STA, 1 SoftAP) */
    uint8_t reserved_02[2];
    uint8_t *addr;         /* node MAC address */
    uint8_t index;         /* the AID's low byte for a SoftAP peer, else 0 */
    uint8_t reserved_09;
    uint16_t aid;          /* node AID (12 bits); its low byte is rc_enable_trc()'s flags */
    uint8_t phy_type;      /* ieee80211_phy_type_get(); becomes trc.phy_mode */
    uint8_t reserved_13[3];
    int32_t rssi;          /* node RSSI; rcUpdatePhyMode() gets rssi + 96 */
    /* node LR rate pair: [0] nonzero selects TRC_PHY_LR, [1] is trc.rs_nrate */
    uint8_t *lr_rates;
    uint8_t max_rate;      /* rcUpdatePhyMode() arguments 4 and 5 */
    uint8_t sig;
    uint8_t htparam;       /* HT A-MPDU parameters: bits 1:0 exponent, 4:2 density */
    uint8_t reserved_27;
};

_Static_assert(offsetof(struct ic_trc_params, addr) == 4, "addr");
_Static_assert(offsetof(struct ic_trc_params, index) == 8, "index");
_Static_assert(offsetof(struct ic_trc_params, aid) == 10, "aid");
_Static_assert(offsetof(struct ic_trc_params, phy_type) == 12, "phy_type");
_Static_assert(offsetof(struct ic_trc_params, rssi) == 16, "rssi");
_Static_assert(offsetof(struct ic_trc_params, lr_rates) == 20, "lr_rates");
_Static_assert(offsetof(struct ic_trc_params, max_rate) == 24, "max_rate");
_Static_assert(offsetof(struct ic_trc_params, sig) == 25, "sig");
_Static_assert(offsetof(struct ic_trc_params, htparam) == 26, "htparam");
_Static_assert(sizeof(struct ic_trc_params) == 28, "ic_set_sta() memsets 28 bytes");

/* ptk_alg and gtk_alg as the one halfword retail stores to clear both. */
typedef uint16_t __attribute__((__may_alias__)) ic_if_key_algs_t;
#define IC_IF_KEY_ALGS(entry) \
    (*(volatile ic_if_key_algs_t *)(void *)&(entry)->ptk_alg)

#endif
