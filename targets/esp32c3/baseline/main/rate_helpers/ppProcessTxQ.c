/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/pp.h"
#include "pp/trc.h"

extern uint8_t g_mesh_is_started;
extern uint8_t g_mesh_is_root;
extern uint8_t is_easy_fragment;

extern uint32_t lmacIsIdle(uint8_t ac);
extern uint32_t pm_is_waked(void);
extern struct esf_buf *ppSearchTxframe(uint32_t);
extern uint32_t trc_isTxAmpduOperational(void *);
extern uint32_t trc_tid_isTxAmpduOperational(void *, uint32_t);
extern struct esf_buf *ppCalTxAMPDULength(struct esf_buf *);
extern void ppAMPDU2Normal(struct esf_buf *);
extern uint32_t lmacRequestTxopQueue(uint32_t);
extern uint32_t ppTxFragmentProc(struct esf_buf *);
extern void lmacReleaseTxopQueue(uint32_t);
extern void pp_coex_tx_request(struct esf_buf *);
extern void lmacTxFrame(struct esf_buf *, uint32_t);

/* PP_EBUF_NODE() is the frame's struct trc (esf_buf+36). Byte 131 of it is
   trc.rate_floor: rcUpdateRate() sets it when the schedule reaches its lowest
   11b or LR rate and trc_init() clears it. A non-A-MPDU frame to a peer at
   that floor (or with easy fragmentation enabled) is fragmented. */

uint32_t ppProcessTxQ(uint32_t queue)
{
    if (!lmacIsIdle((uint8_t)queue))
        return UINT32_MAX;

    if (g_mesh_is_started && !g_mesh_is_root && !pm_is_waked())
        return UINT32_MAX;

    struct esf_buf *frame = ppSearchTxframe(queue);
    if (!frame)
        return UINT32_MAX - 1u;

    struct esf_txdesc *desc = frame->txdesc;
    void *peer = PP_EBUF_NODE(frame);
    uint32_t flags = desc->word0;

    if (flags & PP_TXDESC_AMPDU_ELIGIBLE) {
        if (peer && trc_isTxAmpduOperational(peer)) {
            desc = frame->txdesc;
            peer = PP_EBUF_NODE(frame);
            uint32_t tid = desc->word1 & 15u;

            if (trc_tid_isTxAmpduOperational(peer, tid) &&
                ppCalTxAMPDULength(frame))
                goto transmit;
        }

        ppAMPDU2Normal(frame);
        struct esf_buf *remainder = PP_EBUF_NEXT(frame);
        struct esf_buf *tail = NULL;

        if (remainder) {
            frame->free_next = NULL;
            frame->desc_last->next = NULL;

            struct esf_buf *node = remainder;
            do {
                tail = node;
                node = PP_EBUF_NEXT(node);
                tail->desc_last->next = NULL;
            } while (node);
        }

        desc = frame->txdesc;
        struct pp_txq *txq =
            &pTxRx->txq[PP_TXDESC_QUEUE(PP_TXDESC_WORD4(desc))];

        if (remainder) {
            struct esf_buf *old_head = txq->frames.first;
            PP_EBUF_NEXT(tail) = old_head;
            if (!old_head)
                txq->frames.last = &PP_EBUF_NEXT(tail);
            txq->frames.first = remainder;
        }
        txq->ampdu = NULL;
    } else if (peer &&
               (((const struct trc *)peer)->rate_floor == 1u ||
                is_easy_fragment)) {
        if (frame->len > lmacConfMib.frag_threshold && !(flags & 2u) &&
            lmacRequestTxopQueue(queue) && !ppTxFragmentProc(frame))
            lmacReleaseTxopQueue(queue);
    }

transmit:
    pp_coex_tx_request(frame);
    lmacTxFrame(frame, queue);
    return 0;
}
