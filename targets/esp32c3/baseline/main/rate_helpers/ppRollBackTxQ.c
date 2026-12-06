/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

/* Put a frame back at the head of its software queue. */
void ppRollBackTxQ(struct esf_buf *buf)
{
    struct pp_txrx *const ctx = pTxRx;
    const uint32_t word4 = PP_TXDESC_WORD4(buf->txdesc);
    struct pp_ebuf_queue *const q = &ctx->txq[PP_TXDESC_QUEUE(word4)].frames;
    struct esf_buf *const old_head = q->first;

    PP_EBUF_NEXT(buf) = old_head;
    if (old_head == NULL)
        q->last = &PP_EBUF_NEXT(buf);
    q->first = buf;
}
