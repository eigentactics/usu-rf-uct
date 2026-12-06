/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * libpp.a lmac.o shared state.
 */
#ifndef PP_LMAC_H
#define PP_LMAC_H

#include <stddef.h>
#include <stdint.h>

#include "esf_buf.h"

/*
 * g_lmac_cnt (192 bytes, pp_debug data). Field names are the column headers
 * that retail esf_buf_statis_dump() and dbg_lmac_rxtx_statis_dump() print
 * for each range.
 */
struct lmac_eb_cnt {         /* one per esf_buf pool type */
    uint32_t total_alloc;
    uint32_t total_free;
    uint16_t fail_oom;       /* esf_buf_alloc_dynamic: allocator returned NULL */
    uint16_t fail_fc;        /* pool at its limit or static list empty */
};

struct lmac_tx_cnt {         /* " LMAC TX:" rows, indexed by txdesc word 1 bits 4..7 */
    uint32_t tx_all;         /* lmacTxFrame */
    /* Drop reasons counted by dbg_cnt_lmac_drop(): */
    uint8_t lrc;             /* txdesc->long_retry reached its limit */
    uint8_t src;             /* txdesc->short_retry reached its limit */
    uint8_t age;             /* lmacMSDUAged() */
    uint8_t to;              /* any other drop */
};

#define LMAC_TX_CNT_NUM 5

struct lmac_cnt {
    struct lmac_eb_cnt eb[ESF_BUF_TYPE_COUNT];
    struct lmac_tx_cnt tx[LMAC_TX_CNT_NUM];
    /* " LMAC RX:" row, counted by wDev_ProcessRxSucData / ppRxFragmentProc. */
    uint32_t rx_ampdu;
    uint32_t rx_mpdu;        /* printed as "mdpu" */
    uint32_t rx_mgmt;
    uint32_t rx_ctrl;
    uint16_t rx_frag;
    uint8_t reserved_190[2];
};

_Static_assert(sizeof(struct lmac_eb_cnt) == 12, "eb counter stride");
_Static_assert(offsetof(struct lmac_eb_cnt, total_free) == 4, "total_free");
_Static_assert(offsetof(struct lmac_eb_cnt, fail_oom) == 8, "fail_oom");
_Static_assert(offsetof(struct lmac_eb_cnt, fail_fc) == 10, "fail_fc");
_Static_assert(sizeof(struct lmac_tx_cnt) == 8, "tx counter stride");
_Static_assert(offsetof(struct lmac_tx_cnt, lrc) == 4, "lrc");
_Static_assert(offsetof(struct lmac_tx_cnt, src) == 5, "src");
_Static_assert(offsetof(struct lmac_tx_cnt, age) == 6, "age");
_Static_assert(offsetof(struct lmac_tx_cnt, to) == 7, "to");
_Static_assert(offsetof(struct lmac_cnt, tx) == 132, "tx");
_Static_assert(offsetof(struct lmac_cnt, rx_ampdu) == 172, "rx_ampdu");
_Static_assert(offsetof(struct lmac_cnt, rx_mpdu) == 176, "rx_mpdu");
_Static_assert(offsetof(struct lmac_cnt, rx_mgmt) == 180, "rx_mgmt");
_Static_assert(offsetof(struct lmac_cnt, rx_ctrl) == 184, "rx_ctrl");
_Static_assert(offsetof(struct lmac_cnt, rx_frag) == 188, "rx_frag");
_Static_assert(sizeof(struct lmac_cnt) == 192, "retail g_lmac_cnt size");

extern struct lmac_cnt g_lmac_cnt;

/*
 * lmacConfMib (48 bytes, 4-aligned .data): LMAC transmit configuration.
 * esp_wifi_internal_get_mib() copies all of it out. lmacInit() sets the
 * defaults noted below; names come from the setters and from the
 * esp_wifi_internal_set_rts() log line "threshold: %d mpdu_retry: %d
 * long_ampdu:%d short_ampdu:%d". Lifetimes are in TU (shifted left by 10
 * to microseconds at every use).
 */
struct lmac_msdu_lifetime {
    uint32_t lifetime;      /* lmacMSDUAged(), lmacSetTxFrame() */
    /* lmacAdjustTimestamp() keeps a queued MSDU's timestamp no older than
       now - (lifetime - adjust_margin). */
    uint32_t adjust_margin;
};

/*
 * TX descriptor word 0 bit 22: the frame is an MPDU of an A-MPDU. This is
 * the only name for the bit; every retail reader and writer in libpp.a
 * treats it as A-MPDU membership:
 * - the completion, retry, discard and stop paths (lmacTxDone(),
 *   lmacRetryTxFrame(), lmacEndFrameExchangeSequence(),
 *   lmacDiscardFrameExchangeSequence(), lmacProcess{Short,Long}RetryFail(),
 *   lmacStopTransmit()) hand such frames to ppRecycleAmpdu() or
 *   lmacEndRetryAMPDUFail(), and lmacTxDone() skips the per-MPDU
 *   rcUpdateTxDone() for them;
 * - mac_tx_set_htsig() fills the queue's PLCP registers from the pp_txq
 *   A-MPDU state (the length and per-MPDU state bytes) only when it is
 *   set;
 * - lmacMSDUAged(), lmacAdjustTimestamp(), ppProcessLifeTime() and
 *   lmacSetTxFrame() use msdu_lifetime[0] for it and msdu_lifetime[1]
 *   (the esp_wifi_internal_set_msdu_lifetime() one) otherwise;
 * - ppRecycleAmpdu() and ppDirectRecycleAmpdu() set it on every MPDU of a
 *   completed aggregate before recycling it, and ppResortTxAMPDU() sets it
 *   on each MPDU it takes out of an aggregate, and together with
 *   LMAC_TXDESC_BAR on the head it re-queues.
 * No libpp.a or libnet80211.a store sets it on an aggregate's first
 * transmission, so where the first-pass MPDUs get it is not yet recovered.
 */
#define LMAC_TXDESC_AMPDU 0x00400000u

/* Other TX descriptor word-0 bits the LMAC paths test. */
/* Retry without setting the 802.11 Retry bit in the header
   (lmacProcessShortRetryFail(), lmacProcessLongRetryFail()). */
#define LMAC_TXDESC_NO_RETRY_MARK 0x00000002u
/* The flag lmacRetryTxFrame() reports as "discard flag". */
#define LMAC_TXDESC_DISCARD       0x00020000u
/* The bit lmacTxFrame() reports as "discard flag": it drops the frame
   instead of sending it unless an off-channel operation is in progress. */
#define LMAC_TXDESC_TX_DISCARD    0x00010000u
/* A BlockAckReq: ppFillAMPDUBar() sets it, and lmacEndFrameExchangeSequence()
   reads the block-ack bitmap of its response. */
#define LMAC_TXDESC_BAR           0x00080000u
/* Sent with RTS protection: lmacTxFrame() sets it for a frame longer than
   lmacConfMib.rts_threshold (lmacIsLongFrame()), and such a frame's
   failures and successes count against the long retry counter
   (lmacProcessCollision(), lmacProcessTxopSuccess()). */
#define LMAC_TXDESC_RTS           0x00000100u
/* lmacTxFrame() sets it on an unprotected reported frame and replaces it
   with LMAC_TXDESC_RTS once the frame's rate_attempts reach
   lmacConfMib.rts_mpdu_retry ("mpdu_retry"). */
#define LMAC_TXDESC_RTS_ON_RETRY  0x00001000u
/* Either this or LMAC_TXDESC_RTS keeps lmacProcessCollision() on the short
   retry path; bit 9 is not otherwise named. */
#define LMAC_TXDESC_RETRY_CLASS_MASK 0x00000300u

struct lmac_conf_mib {
    /* lmacInit(): {1536, 1024} and {1024, 512}. The second argument of
       esp_wifi_internal_set_msdu_lifetime() sets msdu_lifetime[1].lifetime.
       [0] applies to frames with LMAC_TXDESC_AMPDU, [1] to the rest. */
    struct lmac_msdu_lifetime msdu_lifetime[2];
    /* The first argument of esp_wifi_internal_set_msdu_lifetime(); the RX
       fragment reassembly timeout in ppRxFragmentProc(). lmacInit(): 512. */
    uint32_t rx_frag_lifetime;
    /* esp_wifi_internal_set_retry_counter(short, long); compared with
       esf_txdesc long_retry/short_retry. lmacInit(): 32 and 32. */
    uint8_t long_retry_limit;
    uint8_t short_retry_limit;
    /* "threshold"; lmacIsLongFrame() is true above it. lmacInit(): 2346,
       the 802.11 dot11RTSThreshold default. */
    uint16_t rts_threshold;
    /* The fragmentation threshold. lmacInit(): 256. ppProcessTxQ() hands a
       frame longer than it to ppTxFragmentProc(), which cuts the payload
       into pieces of this size (512 when it is 0 or would make more than
       four fragments). */
    uint16_t frag_threshold;
    uint8_t reserved_26[2];
    uint16_t reserved_28;           /* lmacInit(): 9 */
    uint8_t reserved_30[6];
    uint32_t reserved_36;           /* lmacInit(): 0x0fff015f */
    uint8_t reserved_40[2];
    uint8_t rts_mpdu_retry;         /* "mpdu_retry" (lmacTxFrame) */
    uint8_t rts_long_ampdu;         /* "long_ampdu" */
    uint8_t rts_short_ampdu;        /* "short_ampdu" */
    /* esp_wifi_set_11b_tx_plcp(enable, mode): lmacSetTxFrame() rewrites
       an 11b rate only while plcp_11b_enable is set, in the direction
       plcp_11b_mode selects. */
    uint8_t plcp_11b_mode;
    uint8_t plcp_11b_enable;
    uint8_t reserved_47;
};

_Static_assert(offsetof(struct lmac_conf_mib, msdu_lifetime[1]) == 8, "msdu_lifetime[1]");
_Static_assert(offsetof(struct lmac_conf_mib, rx_frag_lifetime) == 16, "rx_frag_lifetime");
_Static_assert(offsetof(struct lmac_conf_mib, long_retry_limit) == 20, "long_retry_limit");
_Static_assert(offsetof(struct lmac_conf_mib, short_retry_limit) == 21, "short_retry_limit");
_Static_assert(offsetof(struct lmac_conf_mib, rts_threshold) == 22, "rts_threshold");
_Static_assert(offsetof(struct lmac_conf_mib, frag_threshold) == 24, "frag_threshold");
_Static_assert(offsetof(struct lmac_conf_mib, reserved_28) == 28, "reserved_28");
_Static_assert(offsetof(struct lmac_conf_mib, reserved_36) == 36, "reserved_36");
_Static_assert(offsetof(struct lmac_conf_mib, rts_mpdu_retry) == 42, "rts_mpdu_retry");
_Static_assert(offsetof(struct lmac_conf_mib, rts_long_ampdu) == 43, "rts_long_ampdu");
_Static_assert(offsetof(struct lmac_conf_mib, rts_short_ampdu) == 44, "rts_short_ampdu");
_Static_assert(offsetof(struct lmac_conf_mib, plcp_11b_mode) == 45, "plcp_11b_mode");
_Static_assert(offsetof(struct lmac_conf_mib, plcp_11b_enable) == 46, "plcp_11b_enable");
_Static_assert(sizeof(struct lmac_conf_mib) == 48, "retail lmacConfMib size");
_Static_assert(_Alignof(struct lmac_conf_mib) == 4, "retail lmacConfMib alignment");

extern struct lmac_conf_mib lmacConfMib;

/*
 * Per-access-category transmit state.  lmacInitAc() supplies the contention
 * parameters and lmacTxFrame() consumes them when programming EDCA.  The
 * retry-counter names follow the dedicated short/long retry-failure paths;
 * the TXOP queue name follows lmacRequestTxopQueue()/lmacReleaseTxopQueue().
 */
struct lmac_ac {
    struct esf_buf *frame;
    uint8_t ac;
    uint8_t aifs;
    uint16_t backoff;
    uint8_t cw_current;
    uint8_t cw_min;
    uint8_t cw_max;
    uint8_t short_retry;
    uint8_t long_retry;
    uint8_t reserved_13[5];
    uint8_t state;
    uint8_t reserved_19[5];
    uint16_t txop_limit;
    uint8_t reserved_26[2];
    uint8_t txop_frame_count;
    uint8_t txop_queue;
    uint8_t reserved_30[2];
    uint32_t recycle_count;       /* lmacRecycleMPDU: completed frames */
    uint32_t discard_count;       /* lmacDiscardMSDU: discarded frames */
};

#define LMAC_AC_NUM 5
#define LMAC_TXOP_QUEUE_NUM 3
#define LMAC_TXOP_QUEUE_NONE LMAC_TXOP_QUEUE_NUM

/* Values written and checked by the named transmit completion paths. */
#define LMAC_AC_STATE_IDLE 0
#define LMAC_AC_STATE_TRANSMITTING 1
#define LMAC_AC_STATE_TXOP 2
#define LMAC_AC_STATE_RETRY 3
#define LMAC_AC_STATE_RETRY_FRAME 4
#define LMAC_AC_STATE_COMPLETE 5
#define LMAC_AC_STATE_ERROR 6

_Static_assert(offsetof(struct lmac_ac, frame) == 0, "frame");
_Static_assert(offsetof(struct lmac_ac, ac) == 4, "ac");
_Static_assert(offsetof(struct lmac_ac, aifs) == 5, "aifs");
_Static_assert(offsetof(struct lmac_ac, backoff) == 6, "backoff");
_Static_assert(offsetof(struct lmac_ac, cw_current) == 8, "cw_current");
_Static_assert(offsetof(struct lmac_ac, cw_min) == 9, "cw_min");
_Static_assert(offsetof(struct lmac_ac, cw_max) == 10, "cw_max");
_Static_assert(offsetof(struct lmac_ac, short_retry) == 11, "short_retry");
_Static_assert(offsetof(struct lmac_ac, long_retry) == 12, "long_retry");
_Static_assert(offsetof(struct lmac_ac, state) == 18, "state");
_Static_assert(offsetof(struct lmac_ac, txop_limit) == 24, "txop_limit");
_Static_assert(offsetof(struct lmac_ac, txop_frame_count) == 28, "txop_frame_count");
_Static_assert(offsetof(struct lmac_ac, txop_queue) == 29, "txop_queue");
_Static_assert(offsetof(struct lmac_ac, recycle_count) == 32, "recycle_count");
_Static_assert(offsetof(struct lmac_ac, discard_count) == 36, "discard_count");
_Static_assert(sizeof(struct lmac_ac) == 40, "retail access-category stride");
_Static_assert(_Alignof(struct lmac_ac) == 4, "retail access-category alignment");

extern uint8_t *our_instances_ptr;

/* Set the 802.11 Retry bit in a frame about to be resent; the short and
   long retry-failure paths do this for each MPDU they retry. */
static inline void lmac_mark_retry(const struct esf_buf *eb, uint32_t word0)
{
    esf_buf_wh(eb, word0)->fc1 |= IEEE80211_FC1_RETRY;
}

#endif
