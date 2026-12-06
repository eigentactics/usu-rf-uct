/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/pp.h"
#include "pp/trc.h"

extern void rcGetAmpduSched(uint32_t trc, uint32_t txdesc);
extern uint32_t ppCheckTxAMPDUlength(uint32_t, uint32_t, uint32_t,
                                    uint32_t, uint32_t);
extern uint32_t ppEmptyDelimiterLength(uint32_t);
extern uint32_t ppCalSubFrameLength(uint32_t);
extern void lmacAdjustTimestamp(uint32_t);
extern void ppAssembleAMPDU(uint32_t, uint32_t, uint32_t);
extern void ppPauseTxAMPDU(uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

typedef uint32_t word_alias __attribute__((__may_alias__));
typedef uint16_t half_alias __attribute__((__may_alias__));

/* These offsets are relative to pTxRx + sizeof(pp_txq) * queue_index;
   adding the txq array's base makes the struct fields line up. */
#define TXQ_FIELD_OFFSET(field) \
    (offsetof(struct pp_txrx, txq) + offsetof(struct pp_txq, field))

static inline uint32_t load32(uint32_t addr, unsigned offset)
{
    return *(volatile word_alias *)((uintptr_t)addr + offset);
}

static inline uint8_t load8(uint32_t addr, unsigned offset)
{
    return *(volatile unsigned char *)((uintptr_t)addr + offset);
}

static inline void store32(uint32_t addr, unsigned offset, uint32_t value)
{
    *(volatile word_alias *)((uintptr_t)addr + offset) = value;
}

static inline void store16(uint32_t addr, unsigned offset, uint16_t value)
{
    *(volatile half_alias *)((uintptr_t)addr + offset) = value;
}

static inline void store8(uint32_t addr, unsigned offset, uint8_t value)
{
    *(volatile unsigned char *)((uintptr_t)addr + offset) = value;
}

static inline void set_delimiter_boundary(uint32_t last, uint32_t ctx,
                                          uint32_t length)
{
    uint32_t descriptor = load32(last, offsetof(struct esf_buf, desc_last));
    store32(descriptor, offsetof(struct pp_lldesc, ctrl),
            load32(descriptor, offsetof(struct pp_lldesc, ctrl)) | PP_LLDESC_EOF_MASK);
    /* The high byte of ampdu_state. */
    store8(ctx, TXQ_FIELD_OFFSET(ampdu_state) + 1u, 2);
    store32(ctx, TXQ_FIELD_OFFSET(ampdu_boundary_length),
            length - ppEmptyDelimiterLength(last));
}

uint32_t ppCalTxAMPDULength(uint32_t frame)
{
    uint32_t control = load32(frame, offsetof(struct esf_buf, txdesc));
    /* The retail body loads txdesc into a1 first and leaves it there for the call:
       rcGetAmpduSched(trc, txdesc) writes the aggregate's rate (txdesc byte 12) and
       its rc_sched pointer (byte 28). */
    if ((load32(control, offsetof(struct esf_txdesc, word0)) & ESF_TXDESC_RAW) == 0)
        rcGetAmpduSched(load32(frame, offsetof(struct esf_buf, trc)), control);

    control = load32(frame, offsetof(struct esf_buf, txdesc));
    uint32_t peer = load32(frame, offsetof(struct esf_buf, trc));
    uint32_t queue_index = PP_TXDESC_QUEUE(load32(control, offsetof(struct esf_txdesc, word4)));
    /* An HT40 peer (trc.phy_mode TRC_PHY_HT40 or the one above it). */
    uint32_t special_peer =
        peer != 0 && (uint32_t)load8(peer, offsetof(struct trc, phy_mode)) - TRC_PHY_HT40 < 2u;
    uint32_t queue_offset = sizeof(struct pp_txq) * queue_index;

    _Alignas(16) uint32_t sentinel[11];
    sentinel[10] = frame;
    uint32_t sentinel_addr = (uint32_t)(uintptr_t)sentinel;
    uint32_t last = sentinel_addr;
    uint32_t length = 0;
    int boundary_pending = 1;

    uint32_t ctx = (uint32_t)(uintptr_t)pTxRx + queue_offset;
    store8(ctx, TXQ_FIELD_OFFSET(ampdu_limit_hit), 0);
    store16(ctx, TXQ_FIELD_OFFSET(ampdu_state), 257);
    store32(ctx, TXQ_FIELD_OFFSET(ampdu_boundary_length), 0);
    store8(ctx, TXQ_FIELD_OFFSET(ampdu_seq_span), load8(frame, 27));

    /* The first subframe's sequence byte, from its prefix. */
    uint32_t prefix = load32(frame, offsetof(struct esf_buf, desc));
    prefix = load32(prefix, offsetof(struct pp_lldesc, buf));
    uint32_t start_seq = load8(prefix, offsetof(struct pp_tx_prefix, seq_lo));

    for (;;) {
        uint32_t candidate = load32(last, offsetof(struct esf_buf, free_next));
        if (candidate == 0)
            break;

        uint32_t descriptor = load32(candidate, offsetof(struct esf_buf, desc_last));
        store32(descriptor, offsetof(struct pp_lldesc, ctrl),
                load32(descriptor, offsetof(struct pp_lldesc, ctrl)) & ~PP_LLDESC_EOF_MASK);

        uint32_t added =
            ppCheckTxAMPDUlength(peer, length, start_seq, candidate,
                                 special_peer);
        ctx = (uint32_t)(uintptr_t)pTxRx + queue_offset;
        if (load8(ctx, TXQ_FIELD_OFFSET(ampdu_limit_hit)) != 0 && boundary_pending &&
            special_peer && last != sentinel_addr) {
            boundary_pending = 0;
            set_delimiter_boundary(last, ctx, length);
        }

        if (added == 0) {
            uint32_t tail = last;
            uint32_t next;
            do {
                descriptor = load32(tail, offsetof(struct esf_buf, desc_last));
                store32(descriptor, offsetof(struct pp_lldesc, next), 0);
                next = load32(tail, offsetof(struct esf_buf, free_next));
                if (next != 0)
                    tail = next;
            } while (next != 0);

            store32(last, offsetof(struct esf_buf, free_next), 0);
            uint32_t old_head = load32(ctx, TXQ_FIELD_OFFSET(frames.first));
            store32(tail, offsetof(struct esf_buf, free_next), old_head);
            if (old_head == 0)
                store32(ctx, TXQ_FIELD_OFFSET(frames.last),
                        tail + offsetof(struct esf_buf, free_next));
            store32(ctx, TXQ_FIELD_OFFSET(frames.first), candidate);
            break;
        }

        length += added;
        last = candidate;
    }

    control = load32(frame, offsetof(struct esf_buf, txdesc));
    if ((load32(control, offsetof(struct esf_txdesc, word0)) & LMAC_TXDESC_AMPDU) == 0) {
        (void)ppCalSubFrameLength(frame);
        if (ppCalSubFrameLength(frame) != length) {
            wifi_log(6, 2048, 1, "%s %u\n", "pp.c", 3119);
            for (;;) {
            }
        }
    }

    for (;;) {
        ctx = (uint32_t)(uintptr_t)pTxRx + queue_offset;
        uint32_t candidate = load32(ctx, TXQ_FIELD_OFFSET(frames.first));
        if (candidate == 0)
            break;

        control = load32(candidate, offsetof(struct esf_buf, txdesc));
        if ((load32(control, offsetof(struct esf_txdesc, word0)) & PP_TXDESC_AMPDU_ELIGIBLE) == 0)
            break;

        lmacAdjustTimestamp(candidate);
        uint32_t descriptor = load32(candidate, offsetof(struct esf_buf, desc_last));
        store32(descriptor, offsetof(struct pp_lldesc, ctrl),
                load32(descriptor, offsetof(struct pp_lldesc, ctrl)) & ~PP_LLDESC_EOF_MASK);

        uint32_t added =
            ppCheckTxAMPDUlength(peer, length, start_seq, candidate,
                                 special_peer);
        ctx = (uint32_t)(uintptr_t)pTxRx + queue_offset;
        if (load8(ctx, TXQ_FIELD_OFFSET(ampdu_limit_hit)) != 0 &&
            boundary_pending && special_peer) {
            boundary_pending = 0;
            set_delimiter_boundary(last, ctx, length);
        }

        if (added == 0)
            break;

        uint32_t head = load32(ctx, TXQ_FIELD_OFFSET(frames.first));
        uint32_t next = load32(head, offsetof(struct esf_buf, free_next));
        store32(ctx, TXQ_FIELD_OFFSET(frames.first), next);
        if (next == 0)
            store32(ctx, TXQ_FIELD_OFFSET(frames.last),
                    ctx + TXQ_FIELD_OFFSET(frames.first));

        descriptor = load32(last, offsetof(struct esf_buf, desc_last));
        uint32_t candidate_buffer = load32(candidate, offsetof(struct esf_buf, desc));
        store32(last, offsetof(struct esf_buf, free_next), candidate);
        length += added;
        store32(descriptor, offsetof(struct pp_lldesc, next), candidate_buffer);
        store32(candidate, offsetof(struct esf_buf, free_next), 0);
        last = candidate;
    }

    uint32_t delimiter_adjusted = length - ppEmptyDelimiterLength(last);
    if (boundary_pending) {
        ctx = (uint32_t)(uintptr_t)pTxRx + queue_offset;
        store32(ctx, TXQ_FIELD_OFFSET(ampdu_boundary_length), delimiter_adjusted);
    }

    ppAssembleAMPDU(frame, last, (uint16_t)delimiter_adjusted);
    /* txq[queue_index].ampdu = frame, through retail's address arithmetic. */
    ctx = (uint32_t)(uintptr_t)pTxRx + sizeof(struct pp_txq) * (queue_index + 1u);
    store32(ctx, TXQ_FIELD_OFFSET(ampdu) - sizeof(struct pp_txq), frame);
    ppPauseTxAMPDU(queue_index);
    return frame;
}
