/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern void ppProcessWaitingQueue(void);

void ppDisableQueue(uint32_t queue, uint32_t ac)
{
    struct pp_txrx *const ctx = pTxRx;
    uint32_t mask = ~(UINT32_C(1) << (queue & 31u));

    ctx->ac_queue_mask[ac] &= mask;
    ctx->queue_mask &= mask;
    ppProcessWaitingQueue();
}
