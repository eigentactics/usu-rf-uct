/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * libpp.a(pp.o) TX/RX context: TxRxCxt (nm -S 0x3c0), reached through
 * pTxRx, which wdev_data_init() points at it.
 *
 * TxRxCxt is defined in pp_data.c as a byte array of the retail size and
 * alignment; struct pp_txrx names it for the files that include this header.
 * Only fields with evidence are named (noted inline); the field map comes
 * from tools/structmap.py on the retail archive and the pp.o accessors.
 * Unknown ranges stay reserved_<offset>.
 */
#ifndef PP_PP_H
#define PP_PP_H

#include <stddef.h>
#include <stdint.h>

#include "esf_buf.h"

/* Software TX queues (ppInitTxq(), ppDequeueTxQ() bound the index at 15). */
#define PP_TXQ_NUM 16
/* ppSearchTxQueue() returns this when no queue is free. */
#define PP_TXQ_NONE PP_TXQ_NUM
/* Queues 0-2 are never handed out by ppSearchTxQueue() (it ORs 7 into the
   busy mask); ppInitTxq() marks them blocked. */
#define PP_TXQ_RESERVED_MASK 7u
#define PP_TXQ_ALL_MASK 0xffffu

/* One per LMAC access category: ppCheckTxIdle() polls lmacIsIdle(0..4) and
   passes 0..4 to ppDisableQueue(). */
#define PP_AC_NUM 5

/* Interfaces with a wait queue (ppProcessWaitingQueue() cycles 0, 1). */
#define PP_IFX_NUM 2

/* ppRegisterRxCallback() accepts indexes 0 and 1. */
#define PP_RX_CB_NUM 2
/* tx_cb[] slots, ppRegisterTxCallback() index (pm_attach() uses 5 and 6). */
#define PP_TX_CB_NUM 19

/* SigSpaceMalloc() refuses more than this many outstanding signals. */
#define PP_SIG_SPACE_MAX 50

/* The esf_buf link word (+40) that every pp.o queue uses: dequeue sets the
   head to it, enqueue stores the tail through it (STAILQ next). */
#define PP_EBUF_NEXT(buf) ((buf)->free_next)

/* TX descriptor word 4 (esf_buf.txdesc + 16): bits 23:20 hold the frame's
   software queue and bit 19 its interface (ppMapTxQueue(), ppRollBackTxQ()).
   The same storage as struct esf_txdesc.word4 (pp/esf_buf.h). */
#define PP_TXDESC_WORD4(desc) (((uint32_t *)(desc))[4])
#define PP_TXDESC_QUEUE(word4) (((word4) >> 20) & 15u)
#define PP_TXDESC_IFX(word4) (((word4) >> 19) & 1u)
#define PP_TXDESC_IFX_MASK 0x00080000u

/* esf_buf +36 as a byte pointer: the frame's rate-control state
   (struct esf_buf.trc, pp/esf_buf.h), read by ppMapWaitTxq() and
   ppMapTxQueue(). */
#define PP_EBUF_NODE_OFFSET 36u
#define PP_EBUF_NODE(buf) (*(uint8_t **)((uint8_t *)(buf) + 36))

/* TX descriptor word 0 bit 18: the frame data carries an 8-byte prefix that
   ppMapWaitTxq() skips; ppGetTxQFirstAvail_Locked() holds such frames. */
#define PP_TXDESC_PREFIXED ESF_TXDESC_PREFIXED
/* The same word-0 bit marks a frame eligible for AMPDU assembly in
   ppProcessTxQ(); ppCalTxAMPDULength() takes only frames carrying it. */
#define PP_TXDESC_AMPDU_ELIGIBLE PP_TXDESC_PREFIXED
/* Word-0 bit 22 is pp/lmac.h LMAC_TXDESC_AMPDU (A-MPDU membership);
   ppRecycleAmpdu() sets it on each MPDU before recycling it. */

/*
 * The 8-byte prefix ahead of the 802.11 header of a frame with
 * ESF_TXDESC_PREFIXED: the A-MPDU subframe's delimiter information.
 * ppCalSubFrameLength() computes a subframe's length as the MPDU length
 * (delimiter bits 13:0) padded to 4, plus 4 bytes per delimiter for the
 * empty delimiters and its own; ppEmptyDelimiterLength() and
 * ppAMPDU2Normal() read the same fields, and ppAMPDU2Normal() strips it.
 */
struct pp_tx_prefix {
    union {
        uint32_t delimiter;
        struct {
            uint8_t reserved_0[2];
            /* ppTxProtoProc() stores the low byte of the sequence number
               (seq_ctrl >> 4); ppCheckTxAMPDUlength() bounds an aggregate's
               span of it by pp_txq.ampdu_seq_span. */
            uint8_t seq_lo;
            uint8_t reserved_3;
        };
    };
    uint8_t empty_delimiters;
    uint8_t reserved_5[3];
};

#define PP_TX_PREFIX_MPDU_LEN_MASK 0x3fffu

_Static_assert(offsetof(struct pp_tx_prefix, seq_lo) == 2, "seq_lo");
_Static_assert(offsetof(struct pp_tx_prefix, empty_delimiters) == 4, "empty_delimiters");
_Static_assert(sizeof(struct pp_tx_prefix) == 8, "8-byte TX prefix");

/* First byte of the IEEE 802.11 frame control field.  These are shared by
   the PP queue mapper and coexistence request/release paths. */
#define PP_FC0_TYPE_MASK             0x0cu
#define PP_FC0_TYPE_MGMT             0x00u
#define PP_FC0_TYPE_DATA             0x08u
#define PP_FC0_SUBTYPE_MASK          0xf0u
#define PP_FC0_SUBTYPE_PROBE_REQ     0x40u
#define PP_FC0_SUBTYPE_BEACON        0x80u
#define PP_FC0_SUBTYPE_DISASSOC      0xa0u
#define PP_FC0_SUBTYPE_DEAUTH        0xc0u
/* Masking off the QoS bit makes both Null and QoS Null match. */
#define PP_FC0_DATA_NULL_MASK        0x70u
#define PP_FC0_DATA_NULL             0x40u
/* Second frame-control byte: power-management bit. */
#define PP_FC1_POWER_MGMT            0x10u
/* 802.11 frame control byte 1 More Fragments and Protected Frame bits,
   and the fragment number in the low four bits of Sequence Control
   (ppTxFragmentProc(), ppRxFragmentProc(), is_fragmented_pkt()). */
#define PP_FC1_MORE_FRAG             0x04u
#define PP_FC1_PROTECTED             0x40u
#define PP_SEQ_FRAG_MASK             0x000fu

/* Coexistence events used by the PP transmit request/release pair. */
enum pp_coex_event {
    PP_COEX_EVENT_BEACON = 4,
    PP_COEX_EVENT_MGMT_DISCONNECT = 7,
    PP_COEX_EVENT_NULL_DATA = 9,
    PP_COEX_EVENT_PROBE_REQ = 39,
    PP_COEX_EVENT_OTHER_TX = 40,
};

/* A singly linked esf_buf queue: `last` points at the final element's link
   word, or at `first` when the queue is empty (STAILQ_HEAD layout). */
struct pp_ebuf_queue {
    struct esf_buf *first;
    struct esf_buf **last;
};

static inline void pp_ebuf_queue_init(struct pp_ebuf_queue *q)
{
    q->first = NULL;
    q->last = &q->first;
}

/* The access category of a TID (802.11 UP-to-AC: 6-7 voice, 4-5 video,
   0 and 3 best effort, 1-2 background); larger values map to AC 4. The
   same branch chain appears in ppCheckTxIdle() and ppReSendBar(). */
static inline uint8_t pp_tid_to_ac(uint32_t tid)
{
    if (tid > 7)
        return 4;
    if (tid == 0 || tid == 3)
        return 2;
    if (tid <= 2)
        return 3;
    return (uint8_t)(tid < 6);
}

/*
 * One prebuilt BlockAckReq frame (bars[], pp_data.c: 160 bytes, one per
 * access category 0-3). ppPrepareBarFrame() points an esf_buf at it and
 * ppFillAMPDUBar() fills the 802.11 BlockAckReq body (IEEE 802.11-2020
 * 9.3.1.7: frame control, duration, RA, TA, BAR control, starting sequence
 * control) that starts at +20.
 */
struct pp_bar_frame {
    struct pp_lldesc desc;      /* ppPrepareBarFrame(): size 24 */
    /* ppPrepareBarFrame() stores the frame length in bits 13:0 and keeps
       bits 28:14; it clears reserved_10. */
    uint32_t reserved_c;
    uint16_t reserved_10;
    uint8_t reserved_12[2];
    uint16_t frame_control;     /* PP_FC_BAR */
    uint16_t duration;
    uint8_t ra[6];
    uint8_t ta[6];
    uint16_t bar_control;       /* TID << 12 | PP_BAR_CTL_COMPRESSED */
    uint16_t start_seq;         /* starting sequence number << 4 */
};

/* Frame control of a BlockAckReq (control type, subtype 8). */
#define PP_FC_BAR 0x0084u
/* Frame control byte 1 Retry bit, cleared by ppFillAMPDUBar(). */
#define PP_FC1_RETRY 0x08u
/* BAR control: compressed bitmap. */
#define PP_BAR_CTL_COMPRESSED 0x0004u

/* One software TX queue (48 bytes from TxRxCxt+0x20). */
struct pp_txq {
    struct pp_ebuf_queue frames;   /* ppDequeueTxQ(), ppRollBackTxQ() */
    /* BAR retry count: ppRecordBarRRC() stores it, ppTxqUpdateBitmap()
       adds its last argument, ppResumeTxAMPDU() clears it with
       ampdu_paused. */
    uint8_t bar_rrc;
    /* Set by ppPauseTxAMPDU(), cleared by ppResumeTxAMPDU(); while it is
       clear ppClearTxq() recycles the queue's pending AMPDU. */
    uint8_t ampdu_paused;
    /* The halfword ppTxqUpdateBitmap() stores with the bitmap. */
    uint16_t ba_start;
    /* ppEnableQueue() stores the ppSearchTxQueue() key: TX descriptor word 1
       bits 3:0, byte 128 of the frame's node, and descriptor word 4 bit 19
       (the interface, ppMapTxQueue()). ppGetTxframe() maps tid to its
       access category with the 802.11 UP-to-AC table. */
    uint8_t tid;
    uint8_t peer_id;
    uint8_t ifx;
    /* ppCalTxAMPDULength() copies esf_buf byte 27 here; the length checker
       accepts only sequence-byte deltas below it. */
    uint8_t ampdu_seq_span;
    /* ppGetTxQFirstAvail_Locked() returns no frame while it is set;
       ppInitTxq() sets it for queues 0-2. */
    uint8_t blocked;
    /* Set by ppSearchTxframe() when it takes a frame from the queue, cleared
       by ppEnableQueue(); ppSelectNextQueue() only moves on from a queue
       while it is set, and clears it. */
    uint8_t served;
    uint8_t reserved_12[0x14 - 0x12];
    /* The AMPDU being assembled: ppClearTxq() and ppDirectRecycleAmpdu()
       recycle it. */
    struct esf_buf *ampdu;
    /* The two words ppTxqUpdateBitmap() stores (its fourth and third
       arguments). */
    uint32_t ba_bitmap[2];
    /* Scratch state shared by ppCalTxAMPDULength(),
       ppCheckTxAMPDUlength(), and ppResortTxAMPDU(). */
    uint16_t ampdu_state;
    uint8_t reserved_22[2];
    uint32_t ampdu_boundary_length;
    uint8_t reserved_28[4];
    /* Set when the first peer length limit is exceeded. */
    uint8_t ampdu_limit_hit;
    /* lmacEndFrameExchangeSequence() stores hal_mac_tx_is_cbw40() for the
       hardware queue that carried the last block-acked aggregate. */
    uint8_t ampdu_cbw40;
    uint8_t reserved_2e[0x30 - 0x2e];
};

struct pp_txrx {
    /* Enabled software queues: ppEnableQueue() sets, ppDisableQueue()
       clears; ppSearchTxQueue() treats them as busy. */
    uint32_t queue_mask;
    /* The enabled queues of each access category (ppEnableQueue()'s group,
       ppDisableQueue()'s second argument). */
    uint32_t ac_queue_mask[PP_AC_NUM];
    /* The queue ppSelectNextQueue() serves next for each access category;
       ppInitTxq() sets the first four to 3, 6, 9 and 12. */
    uint8_t ac_current_queue[PP_AC_NUM];
    /* pp_attach() sets reserved_1d to 1 and reserved_1e to 0; no pp.o
       reader. */
    uint8_t reserved_1d;
    uint8_t reserved_1e;
    /* Decremented by ppEnqueueTxDone() for descriptors with bit 26 set. */
    uint8_t reserved_1f;
    struct pp_txq txq[PP_TXQ_NUM];
    /* The BAR frame of each access category: pp_attach() prepares 0-3 with
       ppPrepareBarFrame() and clears the fifth, pp_deattach() recycles 0-3,
       ppReSendBar() and ppSetBarRate() use them. */
    struct esf_buf *bar_frame[PP_AC_NUM];
    /* Frames waiting for a queue, per interface (ppMapWaitTxq()). */
    struct pp_ebuf_queue wait_txq[PP_IFX_NUM];
    /* ppEnqueueTxDone() / ppDequeueTxDone_Locked(). */
    struct pp_ebuf_queue txdone_q;
    /* ppEnqueueRxq() / ppDequeueRxq_Locked(), drained by ppRxPkt(). */
    struct pp_ebuf_queue rxq;
    /* ppRegisterTxCallback() with a zero selector sets the index bit here,
       otherwise in tx_cb_mask_alt; ppProcTxCallback() picks the mask by its
       selector. */
    uint32_t tx_cb_mask;
    uint16_t reserved_358;   /* pp_attach() stores 256; no pp.o reader */
    uint8_t reserved_35a[0x35c - 0x35a];
    uint32_t tx_cb[PP_TX_CB_NUM];
    /* ppRegisterRxCallback(); ppRxPkt() calls rx_cb[0] for descriptor status
       bit 28 and rx_cb[1] for bit 29. */
    uint32_t rx_cb[PP_RX_CB_NUM];
    /* ppRegisterPromisRxCallback(); ppProcessRxPktHdr() calls it. */
    uint32_t promis_rx_cb;
    /* Outstanding SigInMacISR entries (SigSpaceMalloc(), SigSpaceFree()). */
    uint32_t sig_space_used;
    /* RX block size: pp_attach() stores 1600, ppRecycleRxPkt() asserts each
       returned RX descriptor's size matches it. */
    uint32_t rx_block_size;
    uint32_t tx_cb_mask_alt;
};

_Static_assert(sizeof(struct pp_ebuf_queue) == 8, "queue head size");
_Static_assert(offsetof(struct esf_buf, free_next) == 40, "esf_buf link");
_Static_assert(offsetof(struct esf_buf, trc) == PP_EBUF_NODE_OFFSET, "esf_buf trc");
_Static_assert(offsetof(struct esf_txdesc, word4) == 16, "PP_TXDESC_WORD4");

_Static_assert(sizeof(struct pp_bar_frame) == 40, "bars[] entry size");
_Static_assert(offsetof(struct pp_bar_frame, frame_control) == 20, "BAR frame_control");
_Static_assert(offsetof(struct pp_bar_frame, ra) == 24, "BAR ra");
_Static_assert(offsetof(struct pp_bar_frame, ta) == 30, "BAR ta");
_Static_assert(offsetof(struct pp_bar_frame, bar_control) == 36, "BAR bar_control");
_Static_assert(offsetof(struct pp_bar_frame, start_seq) == 38, "BAR start_seq");

_Static_assert(sizeof(struct pp_txq) == 48, "txq size");
_Static_assert(offsetof(struct pp_txq, bar_rrc) == 0x8, "bar_rrc");
_Static_assert(offsetof(struct pp_txq, ampdu_paused) == 0x9, "ampdu_paused");
_Static_assert(offsetof(struct pp_txq, ba_start) == 0xa, "ba_start");
_Static_assert(offsetof(struct pp_txq, tid) == 0xc, "tid");
_Static_assert(offsetof(struct pp_txq, peer_id) == 0xd, "peer_id");
_Static_assert(offsetof(struct pp_txq, ifx) == 0xe, "ifx");
_Static_assert(offsetof(struct pp_txq, ampdu_seq_span) == 0xf, "ampdu_seq_span");
_Static_assert(offsetof(struct pp_txq, blocked) == 0x10, "blocked");
_Static_assert(offsetof(struct pp_txq, served) == 0x11, "served");
_Static_assert(offsetof(struct pp_txq, ampdu) == 0x14, "ampdu");
_Static_assert(offsetof(struct pp_txq, ba_bitmap) == 0x18, "ba_bitmap");
_Static_assert(offsetof(struct pp_txq, ampdu_state) == 0x20, "ampdu_state");
_Static_assert(offsetof(struct pp_txq, ampdu_boundary_length) == 0x24,
               "ampdu_boundary_length");
_Static_assert(offsetof(struct pp_txq, ampdu_limit_hit) == 0x2c,
               "ampdu_limit_hit");
_Static_assert(offsetof(struct pp_txq, ampdu_cbw40) == 0x2d, "ampdu_cbw40");

_Static_assert(sizeof(struct pp_txrx) == 0x3c0, "TxRxCxt size");
_Static_assert(_Alignof(struct pp_txrx) == 4, "TxRxCxt alignment");
_Static_assert(offsetof(struct pp_txrx, ac_queue_mask) == 0x4, "ac_queue_mask");
_Static_assert(offsetof(struct pp_txrx, ac_current_queue) == 0x18, "ac_current_queue");
_Static_assert(offsetof(struct pp_txrx, reserved_1f) == 0x1f, "reserved_1f");
_Static_assert(offsetof(struct pp_txrx, txq) == 0x20, "txq");
_Static_assert(offsetof(struct pp_txrx, bar_frame) == 0x320, "bar_frame");
_Static_assert(offsetof(struct pp_txrx, wait_txq) == 0x334, "wait_txq");
_Static_assert(offsetof(struct pp_txrx, txdone_q) == 0x344, "txdone_q");
_Static_assert(offsetof(struct pp_txrx, rxq) == 0x34c, "rxq");
_Static_assert(offsetof(struct pp_txrx, tx_cb_mask) == 0x354, "tx_cb_mask");
_Static_assert(offsetof(struct pp_txrx, tx_cb) == 0x35c, "tx_cb");
_Static_assert(offsetof(struct pp_txrx, rx_cb) == 0x3a8, "rx_cb");
_Static_assert(offsetof(struct pp_txrx, promis_rx_cb) == 0x3b0, "promis_rx_cb");
_Static_assert(offsetof(struct pp_txrx, sig_space_used) == 0x3b4, "sig_space_used");
_Static_assert(offsetof(struct pp_txrx, rx_block_size) == 0x3b8, "rx_block_size");
_Static_assert(offsetof(struct pp_txrx, tx_cb_mask_alt) == 0x3bc, "tx_cb_mask_alt");

/*
 * s_fragment (16 bytes, pp_data.c): the RX fragment being reassembled.
 * ppRxFragmentProc() caches the first fragment here, appends each next
 * fragment's payload to its frame and checks the PN sequence;
 * ppCalTkipMic() takes `len` as the reassembled length, and
 * ppClearRxFragment() recycles `pkt` and clears it.
 */
struct pp_rx_fragment {
    struct esf_buf *pkt;   /* the first fragment; the reassembly buffer */
    uint16_t len;          /* header plus payload reassembled so far */
    uint8_t reserved_6[2];
    uint32_t pn_lo;        /* PN of the last fragment appended, low word */
    uint32_t pn_hi;        /* and its high 16 bits */
};

_Static_assert(offsetof(struct pp_rx_fragment, len) == 4, "len");
_Static_assert(offsetof(struct pp_rx_fragment, pn_lo) == 8, "pn_lo");
_Static_assert(offsetof(struct pp_rx_fragment, pn_hi) == 12, "pn_hi");
_Static_assert(sizeof(struct pp_rx_fragment) == 16, "s_fragment[16]");

/*
 * Cipher codes: ic_get_ptk_alg()'s result, and TX descriptor word 4 bits
 * 11:8 (PP_TXDESC_CIPHER_MASK). Named by the security header and trailer
 * lengths ppTxFragmentProc() allots each (trailer includes the 4-byte FCS):
 * none 0/4, WEP 4/8, TKIP 8/16 (with the Michael MIC it computes for
 * TKIP only), CCMP 8/12, SMS4 (WAPI) 18/20, GCMP 8/20. ppRxFragmentProc()
 * strips the same header lengths and checks the Michael MIC for TKIP.
 */
enum pp_cipher {
    PP_CIPHER_NONE = 0,
    PP_CIPHER_WEP = 1,
    PP_CIPHER_TKIP = 2,
    PP_CIPHER_CCMP = 3,
    PP_CIPHER_SMS4 = 4,
    PP_CIPHER_GCMP = 9,
};

#define PP_TXDESC_CIPHER_SHIFT 8
#define PP_TXDESC_CIPHER_MASK  0x00000f00u
#define PP_TXDESC_CIPHER(c)    ((uint32_t)(c) << PP_TXDESC_CIPHER_SHIFT)

/* pp_data.c defines bars and TxRxCxt as byte arrays of the same sizes. */
extern struct pp_bar_frame bars[4];
extern struct pp_txrx TxRxCxt;
extern struct pp_txrx *pTxRx;

#endif
