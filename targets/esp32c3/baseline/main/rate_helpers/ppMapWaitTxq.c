/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern uint32_t ppSearchTxQueue(uint32_t, uint32_t, uint32_t, uint32_t);
extern void pp_post(uint32_t, uint32_t);

/* Byte 128 of the frame's node: the ppSearchTxQueue() peer key. */
#define PP_NODE_PEER_ID(node) ((node)[128])

/* Move an interface's waiting frames to their software queues. Non-
   management frames that find no free queue go back on the wait queue.
   Returns 1 when the wait queue held frames. */
uint32_t ppMapWaitTxq(uint32_t ifx)
{
    struct pp_txrx *ctx = pTxRx;
    if ((ctx->queue_mask | PP_TXQ_RESERVED_MASK) == PP_TXQ_ALL_MASK)
        return 0;

    struct pp_ebuf_queue *const wait = &ctx->wait_txq[ifx];
    struct esf_buf *next = wait->first;
    if (next == NULL)
        return 0;

    pp_ebuf_queue_init(wait);

    do {
        struct esf_buf *const buf = next;
        struct esf_txdesc *const txdesc = buf->txdesc;
        struct pp_lldesc *const desc = buf->desc;
        struct esf_buf **const link = &PP_EBUF_NEXT(buf);
        next = *link;

        const uint32_t flags = txdesc->word0;
        const uint8_t *const node = PP_EBUF_NODE(buf);
        const uint8_t *frame = desc->buf;
        if (flags & PP_TXDESC_PREFIXED)
            frame += 8u;

        const uint32_t fc0 = frame[0];
        ctx = pTxRx;
        uint32_t word4 = PP_TXDESC_WORD4(txdesc);
        uint32_t queue;

        if (fc0 & PP_FC0_TYPE_MASK) {
            const uint32_t info = txdesc->word1;
            queue = ppSearchTxQueue(PP_TXDESC_IFX(word4), PP_NODE_PEER_ID(node),
                                    info & 15u, (info >> 4) & 15u);
            if (queue == PP_TXQ_NONE) {
                struct pp_ebuf_queue *const again = &ctx->wait_txq[ifx];
                *link = NULL;
                *again->last = buf;
                again->last = link;
                continue;
            }
        } else {
            queue = PP_TXDESC_QUEUE(word4);
        }

        queue &= 15u;
        word4 = PP_TXDESC_WORD4(txdesc);
        PP_TXDESC_WORD4(txdesc) = (word4 & 0xff0fffffu) | (queue << 20);
        *link = NULL;

        *ctx->txq[queue].frames.last = buf;

        word4 = PP_TXDESC_WORD4(txdesc);
        const uint32_t info = txdesc->word1;
        ctx->txq[PP_TXDESC_QUEUE(word4)].frames.last = link;
        pp_post((info >> 4) & 15u, 0);
    } while (next != NULL);

    return 1;
}
