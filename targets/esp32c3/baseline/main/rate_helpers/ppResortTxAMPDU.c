/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/pp.h"
#include "pp/trc.h"

extern uint32_t GetAccess(uint32_t);
extern void ppCalSubFrameLength(void *);
extern void ppSubFromAMPDU(void *, void *);
extern uint32_t lmacMSDUAged(void *);
extern void lmacRecycleMPDU(uint32_t, void *, uint32_t);
extern void lmacDiscardAgedMSDU(uint32_t, void *, uint32_t);
extern void rcUpdateTxDoneAmpdu2(void *, void *, uint32_t);
extern uint32_t trc_isTxAmpduOperational(void *);
extern uint32_t trc_tid_isTxAmpduOperational(void *, uint32_t);
extern void ppAMPDU2Normal(void *);
extern void ppFillAMPDUBar(uint32_t, const void *, const void *, uint32_t);
extern void ppReSendBar(uint32_t, uint32_t);
extern void ppResumeTxAMPDU(uint32_t);
extern uint32_t ppProcessTxQ(uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Keep the archive's external memcpy call even with builtins enabled. */
extern void *archive_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uintptr_t addr_t;
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t rd8(addr_t p)
{
    return *(const uint8_t *)p;
}

static inline uint16_t rd16(addr_t p)
{
    return *(const alias_u16 *)p;
}

static inline uint32_t rd32(addr_t p)
{
    return *(const alias_u32 *)p;
}

static inline void wr8(addr_t p, uint8_t value)
{
    *(uint8_t *)p = value;
}

static inline void wr16(addr_t p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

static inline void wr32(addr_t p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

/* Keep this file-local copy: the archive compile flags emit the helper out of
   line, so calling pp_tid_to_ac() would change a partial-evidence body. */
static inline uint32_t access_category(uint32_t tid)
{
    if (tid > 7)
        return 4;
    if (tid == 0 || tid == 3)
        return 2;
    if (tid <= 2)
        return 3;
    return tid < 6;
}

/* txq[q] fields addressed from pTxRx + sizeof(pp_txq) * q. */
#define TXQ_FIELD(field) \
    (offsetof(struct pp_txrx, txq) + offsetof(struct pp_txq, field))
/* The same fields addressed from pTxRx + sizeof(pp_txq) * (q + 1). */
#define TXQ_NEXT_FIELD(field) (TXQ_FIELD(field) - sizeof(struct pp_txq))
_Static_assert(TXQ_NEXT_FIELD(ampdu) == 4, "pTxRx + 48 * (q + 1) + 4");

/* The start of the MPDU's data block: its struct pp_tx_prefix. */
static inline addr_t mpdu_header(addr_t node)
{
    return rd32((addr_t)rd32(node + offsetof(struct esf_buf, desc)) +
                offsetof(struct pp_lldesc, buf));
}

/* The EOF bit of the MPDU's last data descriptor. */
static inline uint32_t mpdu_status_bit(addr_t node)
{
    return (rd32(rd32(node + offsetof(struct esf_buf, desc_last)) +
                 offsetof(struct pp_lldesc, ctrl)) >> 30) & 1u;
}

/* The 802.11 header of a BlockAckReq MPDU, else 0. */
static inline addr_t bar_header(addr_t node, uint32_t flags)
{
    if (!(flags & LMAC_TXDESC_BAR))
        return 0;
    return mpdu_header(node) + ((flags & ESF_TXDESC_PREFIXED) ? 8u : 0u);
}

/*
 * The on-stack completion record: a sentinel data descriptor whose `next`
 * is the first MPDU's descriptor, the TX descriptor copy that
 * rcUpdateTxDoneAmpdu2() takes, and the head of a sentinel esf_buf whose
 * free_next starts the MPDU list (ppSubFromAMPDU() unlinks after it).
 */
struct resort_work {
    struct pp_lldesc desc;
    struct esf_txdesc info;
    uint8_t list[offsetof(struct esf_buf, free_next) + 4];
};

_Static_assert(offsetof(struct resort_work, info) == 12, "info");
_Static_assert(offsetof(struct resort_work, list) == sizeof(struct pp_txq),
               "list");
_Static_assert(sizeof(struct resort_work) == 92, "work[LIST_HEAD + 4]");

uint32_t ppResortTxAMPDU(uint32_t index)
{
    /* The record's fields: rcUpdateTxDoneAmpdu2() reads +5/+6/+7 of the
       TX descriptor as attempts and the two subframe counts. */
    enum {
        RC_INFO = offsetof(struct resort_work, info),
        RC_RETRY = RC_INFO + offsetof(struct esf_txdesc, ampdu_attempts),
        RC_ACKED = RC_INFO + offsetof(struct esf_txdesc, ampdu_failed),
        RC_TRIED = RC_INFO + offsetof(struct esf_txdesc, ampdu_tail),
        RC_DETAIL = RC_INFO + offsetof(struct esf_txdesc, ack_snr),
        RC_KIND = RC_INFO + offsetof(struct esf_txdesc, tx_status),
        LIST = offsetof(struct resort_work, list),
        LIST_HEAD = LIST + offsetof(struct esf_buf, free_next)
    };

    _Alignas(4) uint8_t work[sizeof(struct resort_work)];
    const addr_t w = (addr_t)work;
    const uint32_t offset = index * sizeof(struct pp_txq);
    const uint32_t tid = rd8((addr_t)pTxRx + offset +
                             offsetof(struct pp_txrx, txq) +
                             offsetof(struct pp_txq, tid));
    const uint32_t ac = access_category(tid);
    const uint32_t access = GetAccess(ac);
    const addr_t entry = (addr_t)pTxRx + offset;
    const addr_t first = rd32(entry + offsetof(struct pp_txrx, txq) +
                              offsetof(struct pp_txq, ampdu));

    if (first == 0) {
        ppResumeTxAMPDU(index);
        return ppProcessTxQ(ac);
    }

    if (rd8(entry + offsetof(struct pp_txrx, txq) +
            offsetof(struct pp_txq, ampdu_paused)) == 0) {
        wifi_log(6, 2048, 1, "%s %u\n", "pp.c", 3326);
        for (;;) {
        }
    }

    const addr_t first_info = rd32(first + offsetof(struct esf_buf, txdesc));
    archive_memcpy(work + RC_INFO, (const void *)first_info,
                   sizeof(struct esf_txdesc));
    wr8(w + RC_KIND, 5);
    wr32(w + LIST + offsetof(struct esf_buf, desc_last), (uint32_t)w);
    const uint32_t first_data = rd32(first + offsetof(struct esf_buf, desc));
    wr16(w + RC_ACKED, 0);
    wr32(w + LIST_HEAD, first);
    wr32(w + offsetof(struct resort_work, desc.next), first_data);

    /* ampdu_state's high byte is 2 once ppCalTxAMPDULength() set the
       delimiter boundary. */
    uint32_t total;
    if (rd8(entry + TXQ_FIELD(ampdu_cbw40)) == 0 &&
        rd8(entry + TXQ_FIELD(ampdu_state) + 1u) == 2)
        total = rd32(entry + offsetof(struct pp_txrx, txq) +
                     offsetof(struct pp_txq, ampdu_boundary_length));
    else
        total = (uint32_t)rd16(first + offsetof(struct esf_buf, len)) +
                rd16(first + offsetof(struct esf_buf, hdr_len));

    const uint32_t tid_bit = UINT32_C(1) << (tid & 31u);
    uint8_t retry = rd8(first_info + offsetof(struct esf_txdesc, ampdu_attempts));
    const addr_t peer = rd32(first + offsetof(struct esf_buf, trc));
    const uint32_t start_seq = rd16(entry + offsetof(struct pp_txrx, txq) +
                                    offsetof(struct pp_txq, ba_start));
    const uint32_t bitmap_lo = rd32(entry + offsetof(struct pp_txrx, txq) +
                                    offsetof(struct pp_txq, ba_bitmap[1]));
    const uint32_t bitmap_hi = rd32(entry + offsetof(struct pp_txrx, txq) +
                                    offsetof(struct pp_txq, ba_bitmap[0]));
    const uint8_t retry_adjust = rd8(entry + offsetof(struct pp_txrx, txq) +
                                     offsetof(struct pp_txq, bar_rrc));

    addr_t cursor = w + LIST;
    addr_t last_kept = 0;
    addr_t bar = 0;
    uint8_t status_count = 0;

    for (;;) {
        const addr_t node = rd32(cursor + offsetof(struct esf_buf, free_next));
        if (node == 0)
            break;

        const addr_t current = (addr_t)pTxRx + offset;
        if (rd8(current + TXQ_FIELD(ampdu_cbw40)) == 0 &&
            rd8(current + TXQ_FIELD(ampdu_state) + 1u) == 2) {
            if (status_count == 0)
                wr8(w + RC_TRIED, (uint8_t)(rd8(w + RC_TRIED) + 1u));
            status_count = (uint8_t)(status_count + mpdu_status_bit(node));
        } else {
            wr8(w + RC_TRIED, (uint8_t)(rd8(w + RC_TRIED) + 1u));
        }

        const uint32_t delta = (uint8_t)(rd8(mpdu_header(node) +
                                             offsetof(struct pp_tx_prefix, seq_lo)) -
                                         start_seq);
        const int acked =
            delta < 64u &&
            (((delta < 32u ? bitmap_lo : bitmap_hi) >> (delta & 31u)) & 1u);

        if (acked) {
            wr8(w + RC_ACKED, (uint8_t)(rd8(w + RC_ACKED) + 1u));
        } else if (!lmacMSDUAged((void *)node)) {
            if (status_count == 0 ||
                (status_count == 1 && mpdu_status_bit(node) == 1)) {
                const uint32_t flags = rd32(rd32(node + offsetof(struct esf_buf, txdesc)));
                const addr_t header =
                    mpdu_header(node) + ((flags & ESF_TXDESC_PREFIXED) ? 8u : 0u);
                wr8(header + offsetof(struct net80211_frame, fc1),
                    (uint8_t)(rd8(header + offsetof(struct net80211_frame, fc1)) |
                              PP_FC1_RETRY));
            }
            cursor = rd32(cursor + offsetof(struct esf_buf, free_next));
            last_kept = node;
            continue;
        }

        ppCalSubFrameLength((void *)node);
        ppSubFromAMPDU((void *)cursor, (void *)node);
        const addr_t info = rd32(node + offsetof(struct esf_buf, txdesc));
        const uint32_t flags = rd32(info);
        wr32(info, flags | LMAC_TXDESC_AMPDU);

        if (acked) {
            const uint8_t pending = rd8(peer + offsetof(struct trc, ampdu_tid_started));
            if ((pending & tid_bit) == tid_bit) {
                bar = bar_header(node, flags);
                wr8(peer + offsetof(struct trc, ampdu_tid_started),
                    (uint8_t)(pending & ~tid_bit));
            }
            lmacRecycleMPDU(access, (void *)node, 0);
        } else {
            bar = bar_header(node, flags);
            lmacDiscardAgedMSDU(access, (void *)node, 0);
        }
    }

    if (retry_adjust == 0) {
        wr8(w + RC_KIND, 1);
        wr8(w + RC_DETAIL, rd8((addr_t)rd32(first + offsetof(struct esf_buf, txdesc)) +
                               offsetof(struct esf_txdesc, ack_snr)));
    } else {
        retry = (uint8_t)(retry + 1u);
    }
    wr8(w + RC_RETRY, retry);
    rcUpdateTxDoneAmpdu2((void *)peer, work + RC_INFO, (uint16_t)total);

    const addr_t head = rd32(w + LIST_HEAD);
    const uint32_t next_offset = (index + UINT32_C(1)) * sizeof(struct pp_txq);
    if (trc_isTxAmpduOperational((void *)peer) &&
        trc_tid_isTxAmpduOperational((void *)peer, tid)) {
        wr32((addr_t)pTxRx + next_offset + TXQ_NEXT_FIELD(ampdu), head);
        if (head != 0) {
            const addr_t info = rd32(head + offsetof(struct esf_buf, txdesc));
            wr32(info, rd32(info) | (LMAC_TXDESC_AMPDU | LMAC_TXDESC_BAR));
        }
    } else {
        if (head != 0) {
            if (rd32((addr_t)pTxRx + next_offset + TXQ_NEXT_FIELD(ampdu)) == head)
                ppAMPDU2Normal((void *)head);

            addr_t tail = head;
            while (tail != last_kept) {
                const addr_t descriptor = rd32(tail + offsetof(struct esf_buf, desc_last));
                tail = rd32(tail + offsetof(struct esf_buf, free_next));
                wr32(descriptor + offsetof(struct pp_lldesc, next), 0);
            }

            const addr_t queue = (addr_t)pTxRx + offset;
            const uint32_t old_head = rd32(
                queue + offsetof(struct pp_txrx, txq) +
                offsetof(struct pp_txq, frames.first));
            wr32(tail + offsetof(struct esf_buf, free_next), old_head);
            if (old_head == 0)
                wr32(queue + offsetof(struct pp_txrx, txq) +
                     offsetof(struct pp_txq, frames.last),
                     tail + offsetof(struct esf_buf, free_next));
            wr32(queue + offsetof(struct pp_txrx, txq) +
                 offsetof(struct pp_txq, frames.first), head);
        }
        wr32((addr_t)pTxRx + next_offset + TXQ_NEXT_FIELD(ampdu), 0);
    }

    if (bar != 0) {
        const uint32_t seq =
            ((rd16(bar + offsetof(struct net80211_frame, seq_ctrl)) >> 4) + 1u) & 0xfffu;
        ppFillAMPDUBar(tid, (const void *)(bar + offsetof(struct net80211_frame, addr1)),
                       (const void *)(bar + offsetof(struct net80211_frame, addr2)), seq);
        ppReSendBar(tid, index);
        return 0;
    }

    ppResumeTxAMPDU(index);
    return ppProcessTxQ(ac);
}
