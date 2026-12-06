/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern void ppDirectRecycleAmpdu(struct esf_buf *);
extern struct esf_buf *ppDequeueTxQ(uint32_t);
extern void esf_buf_recycle(struct esf_buf *);

uint32_t ppClearTxq(uint32_t queue)
{
    const struct pp_txq *const q = &pTxRx->txq[queue];

    if (q->ampdu_paused == 0) {
        struct esf_buf *const ampdu = q->ampdu;
        if (ampdu != NULL)
            ppDirectRecycleAmpdu(ampdu);
    }

    for (;;) {
        struct esf_buf *const buf = ppDequeueTxQ(queue);
        if (buf == NULL)
            return 0;
        esf_buf_recycle(buf);
    }
}
