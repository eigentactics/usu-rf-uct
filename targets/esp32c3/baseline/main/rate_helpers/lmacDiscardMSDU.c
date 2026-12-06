/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/pp.h"

extern void dbg_cnt_lmac_drop(void *);
extern void lmacTxDone(void *, uint32_t);
extern void *ppDequeueTxQ(uint32_t);

void lmacDiscardMSDU(void *ac_arg, void *msdu, uint8_t reason, uint8_t status)
{
    struct lmac_ac *instance = ac_arg;
    struct esf_buf *frame = msdu;

    if (instance->txop_queue < LMAC_TXOP_QUEUE_NUM) {
        /* Put the frames chained behind this one back at the head of
           their software queue. */
        struct esf_buf *head = PP_EBUF_NEXT(frame);

        if (head != NULL) {
            struct esf_buf *last = head;
            struct esf_buf *next;

            while ((next = PP_EBUF_NEXT(last)) != NULL)
                last = next;

            struct pp_txrx *txrx = pTxRx;
            uint32_t queue_index = PP_TXDESC_QUEUE(frame->txdesc->word4);
            struct pp_txq *queue = &txrx->txq[queue_index];
            struct esf_buf *old_head = queue->frames.first;

            PP_EBUF_NEXT(last) = old_head;
            if (old_head == NULL)
                queue->frames.last = &PP_EBUF_NEXT(last);
            queue->frames.first = head;
        }
    }

    do {
        dbg_cnt_lmac_drop(frame);
        instance->discard_count++;

        struct esf_txdesc *desc = frame->txdesc;
        desc->tx_status = reason;
        uint32_t queue_index = PP_TXDESC_QUEUE(desc->word4);

        /* A fragment other than the last: the rest of the MSDU's fragments
           follow in the queue and are discarded with it. */
        if ((desc->word0 & ESF_TXDESC_FRAGMENT_MASK) != ESF_TXDESC_FRAGMENT) {
            lmacTxDone(frame, status);
            return;
        }

        lmacTxDone(frame, 0);
        frame = ppDequeueTxQ(queue_index);
    } while (frame != NULL);
}
