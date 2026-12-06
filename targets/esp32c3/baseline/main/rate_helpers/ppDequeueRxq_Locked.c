/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

struct esf_buf *ppDequeueRxq_Locked(void)
{
    struct pp_ebuf_queue *const q = &pTxRx->rxq;
    struct esf_buf *const buf = q->first;

    if (buf != NULL) {
        struct esf_buf *const next = PP_EBUF_NEXT(buf);

        q->first = next;
        if (next == NULL)
            q->last = &q->first;
        PP_EBUF_NEXT(buf) = NULL;
    }

    return buf;
}
