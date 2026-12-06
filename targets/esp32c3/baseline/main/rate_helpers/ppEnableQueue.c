/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

/* Bind a software queue to its ppSearchTxQueue() key and enable it in the
   access category's mask. */
void ppEnableQueue(uint32_t queue, uint32_t ifx, uint32_t peer_id,
                   uint32_t tid, uint32_t ac)
{
    struct pp_txrx *const ctx = pTxRx;
    struct pp_txq *const q = &ctx->txq[queue];
    uint32_t bit = UINT32_C(1) << (queue & 31u);

    q->tid = (uint8_t)tid;
    q->peer_id = (uint8_t)peer_id;
    q->ifx = (uint8_t)ifx;
    q->served = 0;

    ctx->ac_queue_mask[ac] |= bit;
    ctx->queue_mask |= bit;
}
