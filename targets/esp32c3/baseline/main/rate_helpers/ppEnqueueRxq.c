/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

/* Returns the new tail link (the retail a0). */
struct esf_buf **ppEnqueueRxq(struct esf_buf *buf)
{
    struct pp_ebuf_queue *const q = &pTxRx->rxq;
    struct esf_buf **const link = &PP_EBUF_NEXT(buf);

    *link = NULL;
    *q->last = buf;
    q->last = link;
    return link;
}
