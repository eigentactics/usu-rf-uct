/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Station connection-manager storage owned by wl_cnx.o.  The retail symbol
 * g_cnxMgr is 0x1008 bytes and starts with four in-place net80211_node BSS
 * records, followed by the reconnect-candidate and connection state.
 *
 * Offsets come from the retail RV32 users and reconstructed single-purpose
 * accessors.  Every named field is pinned below; unknown words remain
 * reserved_<offset> until a consumer establishes their meaning.
 */
#ifndef NET80211_CNX_H
#define NET80211_CNX_H

#include <stddef.h>
#include <stdint.h>
#include "node.h"

#define NET80211_CNX_BSS_SLOTS 4
#define NET80211_CNX_RC_SLOTS  4
#define NET80211_CNX_F_CONNECTING UINT32_C(0x10)
#define NET80211_CNX_HANDOFF_COMPLETE UINT32_C(0x140)
#define NET80211_CNX_BSS_MAX_AGE_TICKS (UINT32_C(30000000) - 1u)

/* Twelve-byte entries allocated and linked by cnx_add_to_blacklist(). */
struct net80211_blacklist_entry {
    uint8_t bssid[6];
    uint8_t reserved_06[2];
    struct net80211_blacklist_entry *next;
};

struct net80211_cnx_mgr {
    uint32_t flags;                   /* +0x0000: initialized to 2; bit 0x10 marks an active connect/handoff */
    uint32_t reserved_0004;           /* +0x0004: bit 0 selects the broad scan path in cnx_sta_connect_cmd() */
    struct net80211_node bss_pool[NET80211_CNX_BSS_SLOTS]; /* +0x0008: cnx_bss_alloc()'s four 1008-byte records */
    struct net80211_node *rc[NET80211_CNX_RC_SLOTS]; /* +0x0fc8: reconnect candidates, ordered by cnx_add_rc() */
    struct net80211_blacklist_entry *blacklist; /* +0x0fd8: head of the BSSID blacklist */
    uint8_t blacklist_count;          /* +0x0fdc: entries linked from blacklist */
    uint8_t rc_metric_flags;          /* +0x0fdd: cnx_cal_rc_util() selects RSSI/state/channel terms with bits 0..3 */
    uint8_t rc_count;                 /* +0x0fde: occupied rc[] slots */
    uint8_t rc_next;                  /* +0x0fdf: cnx_get_next_rc() traversal index */
    struct net80211_node *current_bss; /* +0x0fe0: connected/current BSS, logged by cnx_connect_to_bss() */
    void *connect_entry;              /* +0x0fe4: optional entry inspected before ieee80211_mlme_connect_bss() */
    uint32_t connect_started_at;      /* +0x0fe8: WIFI_MAC_CLOCK_REG sampled before acquiring the channel lock */
    uint32_t handoff_flags;           /* +0x0fec: bits 0x140 mark immediate/handoff connection completion */
    uint8_t reserved_0ff0[4];         /* +0x0ff0: byte 0 contributes to ieee80211_mlme_connect_bss()'s connect flag */
    uint8_t connect_next_ap_timer[20]; /* +0x0ff4: ETSTimer armed by cnx_connect_next_ap() */
};

_Static_assert(offsetof(struct net80211_blacklist_entry, next) == 0x08,
               "blacklist next");
_Static_assert(sizeof(struct net80211_blacklist_entry) == 0x0c,
               "blacklist entry size");
_Static_assert(offsetof(struct net80211_cnx_mgr, bss_pool) == 0x0008,
               "bss_pool");
_Static_assert(offsetof(struct net80211_cnx_mgr, rc) == 0x0fc8, "rc");
_Static_assert(offsetof(struct net80211_cnx_mgr, blacklist) == 0x0fd8,
               "blacklist");
_Static_assert(offsetof(struct net80211_cnx_mgr, blacklist_count) == 0x0fdc,
               "blacklist_count");
_Static_assert(offsetof(struct net80211_cnx_mgr, rc_metric_flags) == 0x0fdd,
               "rc_metric_flags");
_Static_assert(offsetof(struct net80211_cnx_mgr, rc_count) == 0x0fde,
               "rc_count");
_Static_assert(offsetof(struct net80211_cnx_mgr, rc_next) == 0x0fdf,
               "rc_next");
_Static_assert(offsetof(struct net80211_cnx_mgr, current_bss) == 0x0fe0,
               "current_bss");
_Static_assert(offsetof(struct net80211_cnx_mgr, connect_entry) == 0x0fe4,
               "connect_entry");
_Static_assert(offsetof(struct net80211_cnx_mgr, connect_started_at) == 0x0fe8,
               "connect_started_at");
_Static_assert(offsetof(struct net80211_cnx_mgr, handoff_flags) == 0x0fec,
               "handoff_flags");
_Static_assert(offsetof(struct net80211_cnx_mgr, reserved_0ff0) == 0x0ff0,
               "reserved_0ff0");
_Static_assert(offsetof(struct net80211_cnx_mgr, connect_next_ap_timer) == 0x0ff4,
               "connect_next_ap_timer");
_Static_assert(sizeof(struct net80211_cnx_mgr) == 0x1008,
               "retail .bss.g_cnxMgr size");

extern struct net80211_cnx_mgr g_cnxMgr;

/* Byte view for bodies whose retail instruction schedule depends on explicit
 * address arithmetic.  The member name still supplies and pins the offset. */
extern uint8_t net80211_cnx_bytes[sizeof(struct net80211_cnx_mgr)]
    __asm__("g_cnxMgr");
#define NET80211_CNX_BYTES net80211_cnx_bytes
#define NET80211_CNX_OFFSET(member) offsetof(struct net80211_cnx_mgr, member)

#endif
