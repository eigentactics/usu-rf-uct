/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern uint32_t ppDisableQueue(uint32_t queue, uint32_t ac);
extern int __ctzsi2(uint32_t mask);

/* Advance the access category's cursor past the queue it last served,
   disabling that queue when it has drained. Returns the new cursor, or the
   retail a0 of the paths that leave it unchanged. */
uint32_t ppSelectNextQueue(uint32_t ac)
{
    struct pp_txrx *ctx = pTxRx;
    uint32_t queue = ctx->ac_current_queue[ac];
    uint32_t shift = queue & 31u;
    uint32_t bit = UINT32_C(1) << shift;
    uint32_t enabled = ctx->ac_queue_mask[ac];

    if ((enabled & bit) == 0)
        return ac;

    struct pp_txq *const q = &ctx->txq[queue];
    if (q->served == 0)
        return ac;

    struct esf_buf *const head = q->frames.first;
    q->served = 0;

    uint32_t result = ac;
    if (head == NULL && q->ampdu == NULL)
        result = ppDisableQueue(queue, ac);

    ctx = pTxRx;
    enabled = ctx->ac_queue_mask[ac];
    if (enabled == 0)
        return result;

    uint32_t at_or_above = UINT32_MAX << shift;
    uint32_t candidates = enabled & at_or_above & ~bit;
    if (candidates == 0)
        candidates = enabled & ~at_or_above;

    if (candidates == 0)
        return 0;

    result = (uint32_t)__ctzsi2(candidates);
    ctx->ac_current_queue[ac] = (uint8_t)result;
    return result;
}
