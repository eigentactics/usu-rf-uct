/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

/* Dequeue the head of a software queue unless the queue is blocked or the
   head frame still carries its prefix (see ppGetTxQFirstAvail_Locked()). */
struct esf_buf *ppFetchTxQFirstAvail(uint32_t index)
{
    if (index >= PP_TXQ_NUM)
        return NULL;

    struct pp_txq *const q = &pTxRx->txq[index];
    if (q->blocked != 0)
        return NULL;

    struct esf_buf *const head = q->frames.first;
    if (head == NULL)
        return NULL;

    if ((head->txdesc->word0 & PP_TXDESC_PREFIXED) != 0)
        return NULL;

    struct esf_buf *const next = PP_EBUF_NEXT(head);
    q->frames.first = next;
    if (next == NULL)
        q->frames.last = &q->frames.first;

    PP_EBUF_NEXT(head) = NULL;
    return head;
}
