/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern int is_lmac_idle(void);

uint32_t ppTxqEmpty(void)
{
    uint32_t idle = (uint32_t)is_lmac_idle();
    if (idle == 0)
        return 0;

    const struct pp_txrx *const ctx = pTxRx;
    if (ctx->wait_txq[0].first != NULL || ctx->wait_txq[1].first != NULL)
        return 0;

    for (unsigned i = 0; i < PP_TXQ_NUM; ++i) {
        const struct pp_txq *const q = &ctx->txq[i];

        if (q->ampdu_paused == 0 && q->ampdu != NULL)
            return 0;
        if (q->frames.first != NULL)
            return 0;
        if (ctx->txdone_q.first != NULL)
            return 0;
    }

    return idle;
}
