/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * HT and A-MPDU block-ack state used by libnet80211 ieee80211_ht.o.
 *
 * The retail code descends from FreeBSD net80211, and its log strings use
 * FreeBSD names for these structures and fields ("rap mem fail", "rxa_eb mem
 * fail", "age_reorder: null rap", "txa_attempts:%d, state wrong
 * txa_flags:0x%x"), so the names here follow FreeBSD. The values and meanings
 * come from the retail code noted beside each definition, not from FreeBSD.
 * Offsets come from the retail RV32 code and are pinned by the static
 * assertions at the end.
 *
 * The per-node and per-interface HT fields live in node.h and vap.h.
 */
#ifndef NET80211_HT_H
#define NET80211_HT_H

#include <stddef.h>
#include <stdint.h>
#include "ebuf.h"
#include "node.h"
#include "vap.h"

/*
 * net80211_vap.flags_ht (FreeBSD iv_flags_ht). ieee80211_ht_attach()
 * derives each CONF bit from wifi_init_config_t: AMPDU_RX from
 * ampdu_rx_enable, AMPDU_TX from ampdu_tx_enable, AMSDU_TX from
 * amsdu_tx_enable, STBC_RX from g_phy_cap_rx_stbc, and HT40/SGI40 from the
 * 40 MHz bandwidth check. ieee80211_add_htcap_body() maps USEHT40, SHORTGI20
 * and SHORTGI40 onto the HT Capabilities Information bits.
 */
#define IEEE80211_FHT_HT        0x00080000u /* HT supported */
#define IEEE80211_FHT_AMPDU_TX  0x00100000u /* A-MPDU tx enabled */
#define IEEE80211_FHT_AMPDU_RX  0x00200000u /* A-MPDU rx enabled */
#define IEEE80211_FHT_AMSDU_TX  0x00400000u /* A-MSDU tx enabled */
#define IEEE80211_FHT_AMSDU_RX  0x00800000u /* A-MSDU rx enabled */
#define IEEE80211_FHT_USEHT40   0x01000000u /* 20/40 MHz use enabled */
#define IEEE80211_FHT_SHORTGI20 0x04000000u /* short GI in HT20 */
#define IEEE80211_FHT_SHORTGI40 0x08000000u /* short GI in HT40 */
#define IEEE80211_FHT_VENDOR_HT 0x10000000u /* accept/emit pre-standard vendor HT elements */
#define IEEE80211_FHT_STBC_RX   0x80000000u /* STBC rx enabled */

/*
 * net80211_vap.htcaps (FreeBSD iv_htcaps). The low halfword is the HT
 * Capabilities Information field (IEEE 802.11-2020 9.4.2.55.2), emitted by
 * ieee80211_add_htcap_body(); the high bits are driver capabilities.
 */
#define IEEE80211_HTCAP_CHWIDTH40  0x0002u /* supported channel width 20/40 */
#define IEEE80211_HTCAP_SMPS_OFF   0x000cu /* SM power save disabled */
#define IEEE80211_HTCAP_SHORTGI20  0x0020u
#define IEEE80211_HTCAP_SHORTGI40  0x0040u
#define IEEE80211_HTCAP_RXSTBC_1STREAM 0x0100u
#define IEEE80211_HTCAP_DSSSCCK40  0x1000u /* DSSS/CCK in 40 MHz */
#define IEEE80211_HTCAP_40INTOLERANT 0x4000u /* forty MHz intolerant */
#define IEEE80211_HTC_AMPDU        0x00010000u /* A-MPDU tx or rx */
#define IEEE80211_HTC_AMSDU        0x00020000u /* A-MSDU tx */
#define IEEE80211_HTC_HT           0x00040000u /* HT operation */

/*
 * ADDBA/BA session state flags, shared by ieee80211_rx_ampdu.rxa_flags and
 * ieee80211_tx_ampdu.txa_flags. ampdu_rx_start() sets XCHGPEND; the ADDBA
 * response tx callback replaces it with RUNNING|WAITRX; ampdu_rx_stop()
 * clears all three. ieee80211_ampdu_request() sets SETUP|IMMEDIATE, clears
 * NAK and sets XCHGPEND; a refused response sets NAK, an accepted one
 * RUNNING (and AMSDU when both ends allow A-MSDU in A-MPDU).
 */
#define IEEE80211_AGGR_IMMEDIATE 0x0001u /* BA policy: immediate */
#define IEEE80211_AGGR_XCHGPEND  0x0002u /* ADDBA exchange pending */
#define IEEE80211_AGGR_RUNNING   0x0004u /* BA session running */
#define IEEE80211_AGGR_SETUP     0x0008u /* tx session set up */
#define IEEE80211_AGGR_NAK       0x0010u /* peer refused ADDBA */
#define IEEE80211_AGGR_WAITRX    0x0040u /* waiting for the first rx frame */
#define IEEE80211_AGGR_AMSDU     0x0080u /* A-MSDU in A-MPDU allowed */

/*
 * net80211_node.flags (FreeBSD ni_flags). ieee80211_ht_node_init()
 * sets NET80211_NODE_F_HT (node.h), adds AMPDU when the interface has IEEE80211_FHT_AMPDU_TX, and
 * AMSDU_TX when it has IEEE80211_FHT_AMSDU_TX; ieee80211_ht_node_cleanup()
 * clears NET80211_NODE_F_HT.
 */
#define IEEE80211_NODE_AMPDU_RX 0x00000400u
#define IEEE80211_NODE_AMPDU_TX 0x00000800u
#define IEEE80211_NODE_AMPDU    (IEEE80211_NODE_AMPDU_RX | IEEE80211_NODE_AMPDU_TX)
#define IEEE80211_NODE_HTCOMPAT 0x00000080u /* HT capabilities used the vendor OUI form */
#define IEEE80211_NODE_SGI20    0x00008000u /* short GI negotiated for HT20 */
#define IEEE80211_NODE_SGI40    0x00010000u /* short GI negotiated for HT40 */
#define IEEE80211_NODE_AMSDU_TX 0x00080000u

/*
 * Receive reorder state for one TID ("rap"), 40 bytes, allocated by
 * ampdu_rx_start() with _wifi_zalloc(40).
 */
struct ieee80211_rx_ampdu {
    uint32_t rxa_flags;       /* +0x00: IEEE80211_AGGR_* */
    uint32_t rxa_qbytes;      /* +0x04: bytes queued in rxa_eb (ebuf length sum) */
    int16_t rxa_qframes;      /* +0x08: frames queued in rxa_eb */
    uint16_t rxa_seqstart;    /* +0x0a: ADDBA starting sequence number */
    uint16_t rxa_start;       /* +0x0c: start of the current BA window */
    uint16_t rxa_wnd;         /* +0x0e: BA window size, number of rxa_eb slots */
    uint8_t reserved_10[4];
    uint32_t rxa_nframes;     /* +0x14: frames reordered, counted by ieee80211_ampdu_reorder() */
    struct net80211_ebuf **rxa_eb; /* +0x18: reorder slots ("rxa_eb mem fail"), one ebuf per slot */
    void *rxa_private;        /* +0x1c: ADDBA response tx buffer, matched by addba_get_rap_from_private() */
    uint32_t rxa_ba_index;    /* +0x20: hardware BA index from ampdu_alloc_rx_ba_index() */
    uint8_t rxa_hw_status;    /* +0x24: tx status of the ADDBA response, from its tx descriptor */
    uint8_t rxa_status;       /* +0x25: ADDBA response status code we sent (0 = success) */
    uint8_t rxa_token;        /* +0x26: ADDBA dialog token */
    uint8_t reserved_27;
};

/*
 * Transmit BA state for one TID, 120 bytes, allocated by
 * ieee80211_ampdu_request() with _wifi_zalloc(120).
 */
struct ieee80211_tx_ampdu {
    void *txa_ni;             /* +0x00: owning node */
    uint8_t txa_timer[20];    /* +0x04: ETSTimer, ADDBA response timeout (addba_timeout) */
    uint8_t reserved_18[0x2c - 0x18];
    uint16_t txa_flags;       /* +0x2c: IEEE80211_AGGR_* ("txa_flags:0x%x") */
    uint8_t reserved_2e;
    uint8_t txa_tid;          /* +0x2f: TID, passed to ic_ampdu_op() */
    uint8_t txa_token;        /* +0x30: ADDBA dialog token */
    uint8_t reserved_31[0x46 - 0x31];
    uint16_t txa_start;       /* +0x46: starting sequence number, from net80211_node.txseqs */
    uint8_t reserved_48[2];
    uint16_t txa_wnd;         /* +0x4a: BA window size */
    uint8_t txa_attempts;     /* +0x4c: ADDBA attempts ("txa_attempts:%d") */
    uint8_t reserved_4d[0x78 - 0x4d];
};

_Static_assert(sizeof(struct ieee80211_rx_ampdu) == 40, "ampdu_rx_start() allocation");
_Static_assert(offsetof(struct ieee80211_rx_ampdu, rxa_qbytes) == 0x04, "rxa_qbytes");
_Static_assert(offsetof(struct ieee80211_rx_ampdu, rxa_qframes) == 0x08, "rxa_qframes");
_Static_assert(offsetof(struct ieee80211_rx_ampdu, rxa_seqstart) == 0x0a, "rxa_seqstart");
_Static_assert(offsetof(struct ieee80211_rx_ampdu, rxa_start) == 0x0c, "rxa_start");
_Static_assert(offsetof(struct ieee80211_rx_ampdu, rxa_wnd) == 0x0e, "rxa_wnd");
_Static_assert(offsetof(struct ieee80211_rx_ampdu, rxa_nframes) == 0x14, "rxa_nframes");
_Static_assert(offsetof(struct ieee80211_rx_ampdu, rxa_eb) == 0x18, "rxa_eb");
_Static_assert(offsetof(struct ieee80211_rx_ampdu, rxa_private) == 0x1c, "rxa_private");
_Static_assert(offsetof(struct ieee80211_rx_ampdu, rxa_ba_index) == 0x20, "rxa_ba_index");
_Static_assert(offsetof(struct ieee80211_rx_ampdu, rxa_hw_status) == 0x24, "rxa_hw_status");
_Static_assert(offsetof(struct ieee80211_rx_ampdu, rxa_status) == 0x25, "rxa_status");
_Static_assert(offsetof(struct ieee80211_rx_ampdu, rxa_token) == 0x26, "rxa_token");

_Static_assert(sizeof(struct ieee80211_tx_ampdu) == 120, "ieee80211_ampdu_request() allocation");
_Static_assert(offsetof(struct ieee80211_tx_ampdu, txa_timer) == 0x04, "txa_timer");
_Static_assert(offsetof(struct ieee80211_tx_ampdu, txa_flags) == 0x2c, "txa_flags");
_Static_assert(offsetof(struct ieee80211_tx_ampdu, txa_tid) == 0x2f, "txa_tid");
_Static_assert(offsetof(struct ieee80211_tx_ampdu, txa_token) == 0x30, "txa_token");
_Static_assert(offsetof(struct ieee80211_tx_ampdu, txa_start) == 0x46, "txa_start");
_Static_assert(offsetof(struct ieee80211_tx_ampdu, txa_wnd) == 0x4a, "txa_wnd");
_Static_assert(offsetof(struct ieee80211_tx_ampdu, txa_attempts) == 0x4c, "txa_attempts");

#endif
