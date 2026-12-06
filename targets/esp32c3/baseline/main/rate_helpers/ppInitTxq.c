/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

void ppInitTxq(void)
{
    struct pp_txrx *const ctx = pTxRx;

    for (unsigned i = 0; i < PP_TXQ_NUM; ++i) {
        struct pp_txq *const q = &ctx->txq[i];

        q->frames.first = NULL;
        q->frames.last = &q->frames.first;
        q->blocked = 0;
    }

    ctx->txq[0].blocked = 1;
    ctx->txq[1].blocked = 1;
    ctx->txq[2].blocked = 1;
    ctx->txq[2].tid = 8;
    ctx->txq[0].tid = 7;
    ctx->txq[1].tid = 7;

    ctx->queue_mask = 0;
    for (unsigned ac = 0; ac < PP_AC_NUM; ++ac)
        ctx->ac_queue_mask[ac] = 0;

    ctx->ac_current_queue[0] = 3;
    ctx->ac_current_queue[1] = 6;
    ctx->ac_current_queue[2] = 9;
    ctx->ac_current_queue[3] = 12;
}
