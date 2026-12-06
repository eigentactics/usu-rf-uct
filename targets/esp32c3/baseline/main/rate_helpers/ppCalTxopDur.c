/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/pp.h"

extern uint32_t RC_GetCtsTime(uint32_t rate, uint32_t length, uint32_t timing);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

static inline uint32_t load32(uintptr_t address)
{
    return *(const volatile alias_u32 *)address;
}

static inline uint16_t load16(uintptr_t address)
{
    return *(const volatile alias_u16 *)address;
}

static inline uint8_t load8(uintptr_t address)
{
    return *(const volatile uint8_t *)address;
}

static inline void store32(uintptr_t address, uint32_t value)
{
    *(volatile alias_u32 *)address = value;
}

static inline void store16(uintptr_t address, uint16_t value)
{
    *(volatile alias_u16 *)address = value;
}

static inline uintptr_t txrx_base(void)
{
    return (uintptr_t)*(struct pp_txrx * volatile *)&pTxRx;
}

static inline uint16_t packet_length(uintptr_t packet)
{
    uint16_t first = load16(packet + offsetof(struct esf_buf, hdr_len));
    uint16_t second = load16(packet + offsetof(struct esf_buf, len));
    return (uint16_t)(first + second);
}

/* Offsets from pTxRx + sizeof(struct pp_txq) * queue. */
#define TXQ_FIELD_OFFSET(field) \
    (offsetof(struct pp_txrx, txq) + offsetof(struct pp_txq, field))

/*
 * Chain the frames queued behind `packet` on its software queue into one
 * TXOP while the total CTS-protected time stays within `limit`; returns how
 * many were chained and stores the TXOP duration in the first frame. The
 * accessors keep this body's original access shapes.
 */
uint32_t ppCalTxopDur(uint32_t packet, uint32_t limit)
{
    uintptr_t descriptor = load32((uintptr_t)packet + offsetof(struct esf_buf, txdesc));
    uintptr_t queue_offset = sizeof(struct pp_txq) *
        PP_TXDESC_QUEUE(load32(descriptor + offsetof(struct esf_txdesc, word4)));
    uintptr_t candidate = load32(txrx_base() + queue_offset + TXQ_FIELD_OFFSET(frames.first));
    uint32_t count = 0;

    if (candidate == 0)
        return 0;

    uint16_t timing = load16(descriptor + offsetof(struct esf_txdesc, duration));
    uint8_t rate = load8(descriptor + offsetof(struct esf_txdesc, rate));
    uint32_t initial_time = RC_GetCtsTime(rate, packet_length(packet), timing);
    uintptr_t last = packet;
    uint16_t duration = timing;

    for (;;) {
        uintptr_t candidate_descriptor = load32(candidate + offsetof(struct esf_buf, txdesc));
        uint32_t flags = load32(candidate_descriptor + offsetof(struct esf_txdesc, word0));

        /* The same eligibility test as lmacSetTxFrame(). */
        if ((flags & ESF_TXDESC_NO_ACK_MASK) != 0 ||
            (flags & (LMAC_TXDESC_AMPDU | LMAC_TXDESC_BAR)) == LMAC_TXDESC_AMPDU ||
            (flags & (ESF_TXDESC_PREFIXED | ESF_TXDESC_FRAGMENT | ESF_TXDESC_DATA)) != ESF_TXDESC_DATA)
            return count;

        if (load8(txrx_base() + queue_offset + TXQ_FIELD_OFFSET(blocked)) != 0)
            return count;

        uint32_t candidate_time =
            RC_GetCtsTime(rate, packet_length(candidate), timing);
        uint16_t extended = (uint16_t)(duration + candidate_time);

        if (count == 15) {
            duration = extended;
            break;
        }

        /* Flipping the sign bit gives the RV32 signed comparison. */
        uint32_t total = initial_time + extended;
        if ((limit ^ UINT32_C(0x80000000)) <
            (total ^ UINT32_C(0x80000000)))
            break;

        /* Dequeue the head (the candidate) and link it behind `last`. */
        uintptr_t head_slot = txrx_base() + queue_offset + TXQ_FIELD_OFFSET(frames.first);
        uintptr_t next = load32(candidate + offsetof(struct esf_buf, free_next));
        uintptr_t head = load32(head_slot);
        uint32_t new_head = load32(head + offsetof(struct esf_buf, free_next));
        store32(head_slot, new_head);
        if (new_head == 0)
            store32(head_slot + offsetof(struct pp_ebuf_queue, last), (uint32_t)head_slot);

        store32(candidate + offsetof(struct esf_buf, free_next), 0);
        ++count;
        store32(last + offsetof(struct esf_buf, free_next), (uint32_t)candidate);
        last = candidate;
        duration = extended;

        if (next == 0)
            break;
        candidate = next;
    }

    uintptr_t current_descriptor = load32((uintptr_t)packet + offsetof(struct esf_buf, txdesc));
    uintptr_t buffer = load32((uintptr_t)packet + offsetof(struct esf_buf, desc));
    uint32_t flags = load32(current_descriptor + offsetof(struct esf_txdesc, word0));
    uintptr_t frame = load32(buffer + offsetof(struct pp_lldesc, buf));
    if ((flags & ESF_TXDESC_PREFIXED) != 0)
        frame += sizeof(struct pp_tx_prefix);
    store16(frame + offsetof(struct net80211_frame, duration), duration);

    return count;
}
