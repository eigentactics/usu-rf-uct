/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef NET80211_FUNCS_H
#define NET80211_FUNCS_H

#include <stddef.h>

typedef void (*net80211_slot_fn)(void);

/*
 * Cross-archive callback table allocated by net80211_funcs_init().  The
 * first tranche is populated there; net80211_softap_funcs_init() fills the
 * host-AP entries.  Every slot is one RV32 function pointer.
 */
struct net80211_funcs {
    net80211_slot_fn cnx_node_is_existing;                 /* +0x00 */
    net80211_slot_fn cnx_node_search;                      /* +0x04 */
    net80211_slot_fn chm_is_at_home_channel;               /* +0x08 */
    net80211_slot_fn ieee80211_copy_eb_header;             /* +0x0c */
    net80211_slot_fn ieee80211_output_process;             /* +0x10 */
    net80211_slot_fn ieee80211_output_pending_eb;          /* +0x14 */
    net80211_slot_fn wifi_is_started;                      /* +0x18 */
    net80211_slot_fn ieee80211_search_node;                /* +0x1c */
    net80211_slot_fn ieee80211_recycle_cache_eb;           /* +0x20 */
    net80211_slot_fn ieee80211_classify;                   /* +0x24 */
    net80211_slot_fn ieee80211_output_raw_process;         /* +0x28 */
    net80211_slot_fn ic_ebuf_alloc;                        /* +0x2c */
    net80211_slot_fn ic_ebuf_recycle_tx;                   /* +0x30 */
    net80211_slot_fn ieee80211_encap_esfbuf;               /* +0x34 */
    net80211_slot_fn ieee80211_pwrsave;                    /* +0x38 */
    net80211_slot_fn ieee80211_is_tx_allowed;              /* +0x3c */
    net80211_slot_fn wifi_get_macaddr;                     /* +0x40 */
    net80211_slot_fn ieee80211_crypto_encap;               /* +0x44 */
    net80211_slot_fn ieee80211_align_eb;                   /* +0x48 */
    net80211_slot_fn ieee80211_ampdu_request;              /* +0x4c */
    net80211_slot_fn reserved_50;                          /* +0x50 */
    net80211_slot_fn ieee80211_set_tx_desc;                /* +0x54 */
    net80211_slot_fn sta_input;                            /* +0x58 */
    net80211_slot_fn ieee80211_ampdu_reorder;              /* +0x5c */
    net80211_slot_fn ieee80211_crypto_decap;               /* +0x60 */
    net80211_slot_fn ieee80211_decap;                      /* +0x64 */
    net80211_slot_fn sta_rx_eapol;                         /* +0x68 */
    net80211_slot_fn ieee80211_decap_amsdu;                /* +0x6c */
    net80211_slot_fn ic_ebuf_recycle_rx;                   /* +0x70 */
    net80211_slot_fn sta_bip_check;                        /* +0x74 */
    net80211_slot_fn sta_recv_mgmt;                        /* +0x78 */
    net80211_slot_fn sta_recv_ctl;                         /* +0x7c */
    net80211_slot_fn ampdu_dispatch;                       /* +0x80 */
    net80211_slot_fn hostap_input;                         /* +0x84 */
    net80211_slot_fn ampdu_dispatch_as_many_as_possible;   /* +0x88 */
    net80211_slot_fn ampdu_dispatch_movement;              /* +0x8c */
    net80211_slot_fn ampdu_dispatch_all;                   /* +0x90 */
    net80211_slot_fn ampdu_dispatch_upto;                  /* +0x94 */
    net80211_slot_fn ieee80211_ampdu_start_age_timer;      /* +0x98 */
    net80211_slot_fn ic_reset_rx_ba;                       /* +0x9c */
    net80211_slot_fn ieee80211_set_tx_pti;                 /* +0xa0 */
    net80211_slot_fn esp_wifi_get_mode;                    /* +0xa4 */
    net80211_slot_fn wifi_ant_update_empty_func;           /* +0xa8 */
    net80211_slot_fn wifi_rf_phy_enable;                   /* +0xac */
    net80211_slot_fn wifi_rf_phy_disable;                  /* +0xb0 */
    net80211_slot_fn wifi_log;                             /* +0xb4 */
    net80211_slot_fn wifi_softap_cur_max_ap_bss_num;       /* +0xb8 */
    net80211_slot_fn ieee80211_gettid;                     /* +0xbc */
    net80211_slot_fn wifi_create_softap;                   /* +0xc0 */
    net80211_slot_fn wifi_destroy_softap;                  /* +0xc4 */
    net80211_slot_fn wifi_softap_start;                    /* +0xc8 */
    net80211_slot_fn wifi_softap_stop;                     /* +0xcc */
    net80211_slot_fn wifi_softap_set_config;               /* +0xd0 */
    net80211_slot_fn wifi_softap_get_config;               /* +0xd4 */
    net80211_slot_fn reserved_d8;                          /* +0xd8 */
};

_Static_assert(sizeof(net80211_slot_fn) == 4, "RV32 callback pointer");
_Static_assert(offsetof(struct net80211_funcs, hostap_input) == 0x84,
               "hostap_input slot");
_Static_assert(offsetof(struct net80211_funcs, wifi_log) == 0xb4,
               "wifi_log slot");
_Static_assert(offsetof(struct net80211_funcs, wifi_create_softap) == 0xc0,
               "softap callback base");
_Static_assert(offsetof(struct net80211_funcs, wifi_softap_get_config) == 0xd4,
               "softap get-config slot");
_Static_assert(sizeof(struct net80211_funcs) == 0xdc, "net80211 funcs size");

extern struct net80211_funcs *net80211_funcs;

#endif
