/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern void ppAMPDU2Normal(struct esf_buf *);
extern uint32_t ppResumeTxAMPDU(uint32_t);
extern uint32_t pp_post(uint32_t, uint32_t);

/* Turn an AMPDU back into ordinary frames and put them back at the head of
   their software queue; post the queue's access category when asked. */
uint32_t ppRegressAmpdu(struct esf_buf *first, uint32_t post)
{
    uint32_t index = PP_TXDESC_QUEUE(PP_TXDESC_WORD4(first->txdesc));
    struct esf_buf *last = first;

    for (;;) {
        struct esf_buf *const next = PP_EBUF_NEXT(last);
        if (next == NULL)
            break;

        last->desc_last->next = NULL;
        last = next;
    }

    ppAMPDU2Normal(first);

    struct pp_txq *const q = &pTxRx->txq[index];
    struct esf_buf *const old_head = q->frames.first;
    PP_EBUF_NEXT(last) = old_head;
    if (old_head == NULL)
        q->frames.last = &PP_EBUF_NEXT(last);

    q->frames.first = first;
    q->ampdu = NULL;

    uint32_t result = ppResumeTxAMPDU(index);
    if (post == 0)
        return result;

    return pp_post((first->txdesc->word1 >> 4) & 15u, 0);
}
