/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * libpp.a esf_buf.o: the frame buffer ("ebuf") pools.
 *
 * Every pool is one 20-byte entry of g_eb_list_desc[], indexed by the pool
 * type that each esf_buf carries at +26. Names come from the retail
 * esf_buf_statis_dump() table header ("t max alloc total_alloc total_free
 * fail_fc fail_oom") and from the esf_buf_setup() log lines that report
 * each pool; unknown ranges stay reserved_<offset>.
 */
#ifndef PP_ESF_BUF_H
#define PP_ESF_BUF_H

#include <stddef.h>
#include <stdint.h>

#include "../net80211/frame.h"
#include "lldesc.h"

struct rc_sched;
struct trc;

/* Pool types named by the esf_buf_setup() log line that reports each one. */
enum esf_buf_type {
    ESF_BUF_TYPE_TX = 1,         /* "Init static/dynamic tx buffer num" */
    ESF_BUF_TYPE_MGMT_SHORT = 3, /* "Init management short buffer num" */
    ESF_BUF_TYPE_HDR_ONLY = 5,   /* esf_buf_setup's four eb_space headers */
    ESF_BUF_TYPE_RX_DATA = 7,    /* "Init data frame dynamic rx buffer num" */
    ESF_BUF_TYPE_RX_MGMT = 8,    /* "Init static/dynamic rx mgmt buffer num" */
    ESF_BUF_TYPE_TX_CACHE = 9,   /* "Init tx cache buffer num" */
    ESF_BUF_TYPE_TX_FG = 10,     /* "Init static tx FG buffer num" */
};

#define ESF_BUF_TYPE_COUNT 11

/*
 * The 36-byte TX descriptor each esf_buf points at (+44). esf_buf_alloc()
 * ORs the pool's txdesc_init into word 0 and sets the low nibble of word 1;
 * esf_buf_recycle() clears all 36 bytes.
 */
struct esf_txdesc {
    uint32_t word0;
    union {
        uint32_t word1;  /* bits 7:4 index g_lmac_cnt.tx[] (dbg_cnt_lmac_drop) */
        struct {
            uint8_t reserved_retry_4;
            uint8_t rate_attempts; /* incremented by both LMAC retry-fail paths */
            uint8_t short_retry; /* lmacProcessShortRetryFail: ++, limit lmacConfMib[21] */
            uint8_t long_retry;  /* lmacProcessLongRetryFail: ++, limit lmacConfMib[20] */
        };
        /* The AMPDU completion record reuses the same four bytes.  Retail
           rcUpdateTxDoneAmpdu2 loads +5/+6/+7 as attempts, failed subframes
           and the final attempt's subframe count, respectively. */
        struct {
            uint8_t reserved_ampdu_4;
            uint8_t ampdu_attempts;
            uint8_t ampdu_failed;
            uint8_t ampdu_tail;
        };
    };
    uint8_t reserved_8[2];
    /* ppCalFrameTimes() computes it; lmacRetryTxFrame() copies it into the
       802.11 Duration/ID field of the frame it resends. */
    uint16_t duration;
    /* The rate index the frame goes out at; mac_tx_set_htsig() takes 16-31
       as HT MCS 0-7 (bits 2:0) and sets the HT-SIG MCS-above-23 bit. */
    uint8_t rate;
    /* The ACK SNR of a completed frame: lmacProcessTxSuccess() stores it
       (127 from lmacProcessTxopQComplete()), and rcUpdateTxDone() passes it
       plus wDevCtrl.rssi_offset to rcUpdateAckSnr(). */
    uint8_t ack_snr;
    /* ppCalFrameTimes() stores the RC_GetCtsTime() result here, next to
       the ACK time it stores in `duration`. */
    uint16_t cts_time;
    union {
        /* Bits 23:20 hold the frame's software queue and bit 19 its
           interface (ppMapTxQueue(), ppRollBackTxQ()); see pp/pp.h. */
        uint32_t word4;
        struct {
            uint8_t reserved_word4_16[3];
            /* The TX result: lmacProcessTxSuccess() and lmacRecycleMPDU()
               store 1, lmacDiscardMSDU() its drop reason. ppProcTxDone()
               passes `tx_status == 1` as the txStatus argument of the
               esp_wifi_internal_tx_done_cb_t callback (esp_private/wifi.h). */
            uint8_t tx_status;
        };
    };
    /* The tx_cb[] indexes (pp/pp.h struct pp_txrx) ppProcTxCallback() calls
       for this frame, one bit each; ppDiscardMPDU() clears it. */
    uint32_t cb_mask;
    /* WIFI_MAC_CLOCK_REG when the frame was queued: lmacMSDUAged() ages
       the frame from it, lmacAdjustTimestamp() clamps it to the lifetime. */
    uint32_t timestamp;
    /* The retry schedule the frame was sent with (rcGetSched()):
       rcReachRetryLimit() compares rate_attempts with its retry_limit,
       rcUpdateTxDone() matches it against trc.cur_sched. */
    const struct rc_sched *sched;
    uint8_t reserved_32[4];
};

_Static_assert(offsetof(struct esf_txdesc, word1) == 4, "word1");
_Static_assert(offsetof(struct esf_txdesc, rate_attempts) == 5, "rate_attempts");
_Static_assert(offsetof(struct esf_txdesc, short_retry) == 6, "short_retry");
_Static_assert(offsetof(struct esf_txdesc, long_retry) == 7, "long_retry");
_Static_assert(offsetof(struct esf_txdesc, ampdu_attempts) == 5, "ampdu_attempts");
_Static_assert(offsetof(struct esf_txdesc, ampdu_failed) == 6, "ampdu_failed");
_Static_assert(offsetof(struct esf_txdesc, ampdu_tail) == 7, "ampdu_tail");
_Static_assert(offsetof(struct esf_txdesc, duration) == 10, "duration");
_Static_assert(offsetof(struct esf_txdesc, rate) == 12, "rate");
_Static_assert(offsetof(struct esf_txdesc, ack_snr) == 13, "ack_snr");
_Static_assert(offsetof(struct esf_txdesc, cts_time) == 14, "cts_time");
_Static_assert(offsetof(struct esf_txdesc, word4) == 16, "word4");
_Static_assert(offsetof(struct esf_txdesc, cb_mask) == 20, "cb_mask");
_Static_assert(offsetof(struct esf_txdesc, tx_status) == 19, "tx_status");
_Static_assert(offsetof(struct esf_txdesc, timestamp) == 24, "timestamp");
_Static_assert(offsetof(struct esf_txdesc, sched) == 28, "sched");
_Static_assert(sizeof(struct esf_txdesc) == 36, "memset(txdesc, 0, 36)");

/*
 * Buffer header. A static header is 48 bytes (eb_space[192] holds four);
 * esf_buf_alloc_dynamic() allocates 96 bytes of header ahead of the data:
 * this struct, then the data descriptor (+48), then the TX descriptor (+60).
 */
struct esf_buf {
    uint8_t reserved_0[4];
    struct pp_lldesc *desc;      /* data block: desc->buf = data + headroom */
    struct pp_lldesc *desc_last; /* alloc_dynamic: same descriptor as desc */
    /* The number of data descriptors from desc to desc_last: 1 for
       esf_buf_alloc_dynamic() and ppPrepareBarFrame(); for an RX block
       buffer, ppRecycleRxPkt() hands this many RX blocks back to
       wDev_AppendRxBlocks(); ppAddTimCount() handles 1 or 2 and
       ppRxProtoProc() reads a beacon only from a single block. */
    uint16_t desc_count;
    uint8_t reserved_14[2];
    uint8_t *data;               /* start of the data block, before headroom */
    /* The bytes ahead of the payload: ppAMPDU2Normal() subtracts the
       8-byte TX prefix when it strips it and sets len to the MPDU length
       minus this; lmacIsLongFrame(), trc_NeedRTS() and ppCalFrameTimes()
       take hdr_len + len as the frame length. esf_buf_recycle clears it. */
    uint16_t hdr_len;
    uint16_t len;                /* esf_buf_alloc's len argument */
    uint8_t reserved_24[2];
    uint8_t type;                /* enum esf_buf_type; selects g_eb_list_desc[] */
    uint8_t reserved_27[9];
    /* The destination's rate-control state (pp/trc.h): rcGetRate(),
       trc_isTxAmpduOperational() and trc_onPPTxDone() take it;
       ppPrepareBarFrame() stores rc_get_trc_by_index(0). */
    struct trc *trc;
    struct esf_buf *free_next;   /* static pool free list link */
    struct esf_txdesc *txdesc;
};

_Static_assert(offsetof(struct esf_buf, desc) == 4, "desc");
_Static_assert(offsetof(struct esf_buf, desc_last) == 8, "desc_last");
_Static_assert(offsetof(struct esf_buf, desc_count) == 12, "desc_count");
_Static_assert(offsetof(struct esf_buf, data) == 16, "data");
_Static_assert(offsetof(struct esf_buf, hdr_len) == 20, "hdr_len");
_Static_assert(offsetof(struct esf_buf, len) == 22, "len");
_Static_assert(offsetof(struct esf_buf, type) == 26, "type");
_Static_assert(offsetof(struct esf_buf, trc) == 36, "trc");
_Static_assert(offsetof(struct esf_buf, free_next) == 40, "free_next");
_Static_assert(offsetof(struct esf_buf, txdesc) == 44, "txdesc");
_Static_assert(sizeof(struct esf_buf) == 48, "eb_space holds 4 x 48 bytes");

/* g_eb_list_desc[type]: one pool. */
struct esf_buf_list_desc {
    struct esf_buf *free_head; /* static pools: esf_buf_alloc pops, recycle pushes */
    uint32_t txdesc_init;      /* ORed into txdesc->word0; copied for dynamic */
    uint8_t type;              /* "t" in esf_buf_statis_dump */
    uint8_t reserved_9;
    uint16_t static_num;       /* esf_buf_setup_static's count */
    uint8_t headroom;          /* bytes ahead of the payload in the data block */
    uint8_t reserved_13;
    uint16_t alloc;            /* "alloc": dynamic buffers outstanding */
    uint16_t max;              /* "max": dynamic limit, 0 = unlimited */
    uint8_t reserved_18[2];
};

_Static_assert(offsetof(struct esf_buf_list_desc, txdesc_init) == 4, "txdesc_init");
_Static_assert(offsetof(struct esf_buf_list_desc, type) == 8, "type");
_Static_assert(offsetof(struct esf_buf_list_desc, static_num) == 10, "static_num");
_Static_assert(offsetof(struct esf_buf_list_desc, headroom) == 12, "headroom");
_Static_assert(offsetof(struct esf_buf_list_desc, alloc) == 14, "alloc");
_Static_assert(offsetof(struct esf_buf_list_desc, max) == 16, "max");
_Static_assert(sizeof(struct esf_buf_list_desc) == 20, "list entry stride");
_Static_assert(ESF_BUF_TYPE_COUNT * sizeof(struct esf_buf_list_desc) == 220,
               "retail .data.g_eb_list_desc size");

extern struct esf_buf_list_desc g_eb_list_desc[ESF_BUF_TYPE_COUNT];

/* TX descriptor word 0 bit 18: the frame data carries an 8-byte prefix
   ahead of the 802.11 header (pp/pp.h PP_TXDESC_PREFIXED). */
#define ESF_TXDESC_PREFIXED 0x00040000u

/*
 * Other TX descriptor word-0 bits, named by the paths that test them. The
 * LMAC-only ones (A-MPDU membership, BAR, discard, no-retry-mark) are in
 * pp/lmac.h.
 */
/* ppTxProtoProc() sets it for a group-addressed frame (addr1 bit 0); it
   is the bit pp/lmac.h calls LMAC_TXDESC_NO_RETRY_MARK, and with bit 10
   it forms ESF_TXDESC_NO_ACK_MASK. ppTxProtoProc() sets the probe bits
   only on frames without it. */
#define ESF_TXDESC_GROUP_ADDR    0x00000002u
/* ppTxProtoProc(): set on a data frame that is not a (QoS) Null; rate
   control picks trc.fix_rate[0] or [1] by it, and lmacSetTxFrame() and
   ppCalTxopDur() chain only such frames into a TXOP. */
#define ESF_TXDESC_DATA          0x00000008u
/* ppTxProtoProc(): an individually addressed probe request / response. */
#define ESF_TXDESC_PROBE_REQ     0x00000800u
#define ESF_TXDESC_PROBE_RESP    0x08000000u
/* Either bit means no ACK is expected: ppCalFrameTimes() charges no ACK
   time, lmacProcessTxopSuccess() takes the no-ACK completion path. */
#define ESF_TXDESC_NO_ACK_MASK   0x00000402u
/* The frame's completion is reported (rate control, PM and the tx-done
   callback) by ppProcTxDone(); ppCheckIsConnTraffic() counts such frames
   as connection traffic. */
#define ESF_TXDESC_REPORT_DONE   0x00002000u
/* ppProcTxDone() trims the frame's 4-byte tail and requeues it. */
#define ESF_TXDESC_TRIM_TAIL     0x00800000u
/* ppEnqueueTxDone() does not queue the frame for TX done; it only
   decrements pp_txrx.reserved_1f. */
#define ESF_TXDESC_NO_TXDONE     0x04000000u
/* Bits 7:6, the fragments of one MSDU: ppTxFragmentProc() sets
   ESF_TXDESC_FRAGMENT on the first fragment and every one it allocates,
   then FRAGMENT | LAST_FRAGMENT on the last (and clears FRAGMENT again on
   rollback). With only FRAGMENT set, more fragments of the same MSDU follow
   it: lmacDiscardMSDU() discards them with it, lmacSetTxFrame() counts the
   chained ones into its TXOP and mac_tx_set_txop_q() tests the same 2:
   ppCalTxopDur() and lmacSetTxFrame() keep fragments out of a data TXOP. */
#define ESF_TXDESC_FRAGMENT      0x00000080u
#define ESF_TXDESC_LAST_FRAGMENT 0x00000040u
#define ESF_TXDESC_FRAGMENT_MASK (ESF_TXDESC_FRAGMENT | ESF_TXDESC_LAST_FRAGMENT)
/* A frame from esp_wifi_80211_tx(), which sets it on the frame it builds:
   ieee80211_output_process() hands such frames to
   ieee80211_output_raw_process(), ieee80211_copy_eb_header() copies their
   whole TX descriptor, ppCalTxAMPDULength() keeps their rate (no
   rcGetAmpduSched()), and mac_tx_set_htsig()/mac_tx_set_plcp1() take the
   bandwidth from TX descriptor word 4 bit 18 for them. */
#define ESF_TXDESC_RAW           0x00004000u
/* Set on every header-only buffer by the pool's txdesc_init (retail
   .data g_eb_list_desc[ESF_BUF_TYPE_HDR_ONLY] is 0x00200000); its only
   allocator is ppPrepareBarFrame(), so it marks a BlockAckReq frame
   allocated by pp: lmacEndFrameExchangeSequence() and
   lmacDiscardFrameExchangeSequence() take the BAR-retry path for it,
   rcGetRate() keeps its rate, ppCheckIsConnTraffic() counts it. */
#define ESF_TXDESC_HDR_ONLY      0x00200000u

/* An FTM frame whose transmit timestamps are wanted: lmacTxFrame() calls
   wDev_ftm_set_t1t4() for it and lmac_record_txtime() records t1/t4 only
   with it set. */
#define ESF_TXDESC_FTM_TIMESTAMP 0x20000000u

/* The 802.11 header of a TX frame: the start of its data block, past the
   prefix when TX descriptor word 0 (`word0`) has ESF_TXDESC_PREFIXED. */
static inline struct net80211_frame *esf_buf_wh(const struct esf_buf *eb,
                                                uint32_t word0)
{
    uint8_t *data = eb->desc->buf;

    if (word0 & ESF_TXDESC_PREFIXED)
        data += 8;
    return (struct net80211_frame *)data;
}

#endif
