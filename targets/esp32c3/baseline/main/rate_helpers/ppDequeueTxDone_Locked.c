/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

__attribute__((section(".wifiextrairam.49")))
struct esf_buf *ppDequeueTxDone_Locked(void)
{
    struct pp_ebuf_queue *const q = &pTxRx->txdone_q;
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
