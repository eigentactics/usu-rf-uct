/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern void esf_buf_recycle(struct esf_buf *buf);
extern void ppClearTxq(uint8_t queue);
extern struct esf_buf *ppDequeueTxDone_Locked(void);
extern uint32_t ppClearRxFragment(void);

static void drain_wait_txq(unsigned ifx)
{
    for (;;) {
        struct pp_ebuf_queue *const q = &pTxRx->wait_txq[ifx];
        struct esf_buf *const buf = q->first;

        if (buf == NULL)
            return;

        struct esf_buf *const next = PP_EBUF_NEXT(buf);

        q->first = next;
        if (next == NULL)
            q->last = &q->first;

        PP_EBUF_NEXT(buf) = NULL;
        esf_buf_recycle(buf);
    }
}

uint32_t pp_stop_sw_txq(void)
{
    drain_wait_txq(0);
    drain_wait_txq(1);

    for (uint8_t queue = 0; queue < PP_TXQ_NUM; ++queue)
        ppClearTxq(queue);

    for (;;) {
        struct esf_buf *const buf = ppDequeueTxDone_Locked();
        if (buf == NULL)
            break;
        esf_buf_recycle(buf);
    }

    return ppClearRxFragment();
}
