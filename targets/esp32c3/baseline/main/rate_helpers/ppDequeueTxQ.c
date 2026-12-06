/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

struct esf_buf *ppDequeueTxQ(uint32_t index)
{
    if (index >= PP_TXQ_NUM)
        return NULL;

    struct pp_ebuf_queue *const q = &pTxRx->txq[index].frames;
    struct esf_buf *const buf = q->first;

    if (buf == NULL)
        return NULL;

    struct esf_buf *const next = PP_EBUF_NEXT(buf);
    q->first = next;
    if (next == NULL)
        q->last = &q->first;
    PP_EBUF_NEXT(buf) = NULL;
    return buf;
}
