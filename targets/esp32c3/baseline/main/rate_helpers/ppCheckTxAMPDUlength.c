/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pp.h"
#include "pp/trc.h"

extern uint32_t roundup2(uint32_t value, uint32_t alignment);

/* Offsets from pTxRx + sizeof(pp_txq) * queue_index. */
#define TXQ_FIELD_OFFSET(field) \
    (offsetof(struct pp_txrx, txq) + offsetof(struct pp_txq, field))

static uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

/*
 * Whether `packet` still fits the A-MPDU being built for peer `arg0` (its
 * struct trc), which is `arg1` bytes long so far and starts at sequence
 * byte `arg2`; returns the subframe length, or 0. With `arg4` zero the
 * half limit already ends the aggregate. The byte-wise loads keep this
 * body's original access shapes.
 */
uint32_t ppCheckTxAMPDUlength(uint32_t arg0, uint32_t arg1, uint32_t arg2,
                            uint32_t arg3, uint32_t arg4)
{
    const uint8_t *limits = (const uint8_t *)(uintptr_t)arg0;   /* struct trc */
    const uint8_t *packet = (const uint8_t *)(uintptr_t)arg3;
    const uint8_t *link = (const uint8_t *)(uintptr_t)load_le32(
        packet + offsetof(struct esf_buf, desc));
    const uint8_t *prefix = (const uint8_t *)(uintptr_t)load_le32(
        link + offsetof(struct pp_lldesc, buf));

    uint32_t rounded = roundup2(load_le32(prefix + offsetof(struct pp_tx_prefix, delimiter)) &
                                PP_TX_PREFIX_MPDU_LEN_MASK, 4u);
    const uint8_t *info = (const uint8_t *)(uintptr_t)load_le32(
        packet + offsetof(struct esf_buf, txdesc));
    uint32_t total = arg1 + (rounded & 0xffffu);
    uint32_t slot_offset =
        PP_TXDESC_QUEUE(load_le32(info + offsetof(struct esf_txdesc, word4))) *
        sizeof(struct pp_txq);

    if (total > load_le16(limits + offsetof(struct trc, ampdu_limit_half))) {
        ((uint8_t *)pTxRx)[slot_offset + TXQ_FIELD_OFFSET(ampdu_limit_hit)] = 1;
        if (arg4 == 0)
            return 0;
    }

    if (total > load_le16(limits + offsetof(struct trc, ampdu_limit)))
        return 0;

    const uint8_t *slot = (const uint8_t *)pTxRx + slot_offset;
    uint32_t delta = ((uint32_t)prefix[offsetof(struct pp_tx_prefix, seq_lo)] - arg2) & 0xffu;
    if (delta >= slot[TXQ_FIELD_OFFSET(ampdu_seq_span)])
        return 0;

    return (rounded + 4u * ((uint32_t)prefix[offsetof(struct pp_tx_prefix, empty_delimiters)] + 1u)) &
           0xffffu;
}
