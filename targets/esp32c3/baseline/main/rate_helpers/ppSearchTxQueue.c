/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern int __ctzsi2(uint32_t);
extern int __clzsi2(uint32_t);
extern void ppEnableQueue(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

/* Find the enabled queue of this access category bound to (ifx, peer_id,
   tid), or pick and enable a free one; PP_TXQ_NONE when none is free. */
uint32_t ppSearchTxQueue(uint32_t ifx, uint32_t peer_id, uint32_t tid,
                         uint32_t ac)
{
    const struct pp_txrx *const ctx = pTxRx;
    uint32_t candidates_ac = ctx->ac_queue_mask[ac];
    uint32_t enabled = ctx->queue_mask;
    uint32_t selected;

    if (candidates_ac == 0) {
        selected = ctx->ac_current_queue[ac];
        if (((enabled >> (selected & 31u)) & 1u) == 0) {
            ppEnableQueue(selected, ifx, peer_id, tid, ac);
            return selected;
        }
    } else {
        do {
            uint32_t index = (uint32_t)__ctzsi2(candidates_ac);
            const struct pp_txq *const q = &ctx->txq[index];

            if (q->tid == tid && q->peer_id == peer_id && q->ifx == ifx)
                return (uint8_t)index;

            candidates_ac &= ~(UINT32_C(1) << (index & 31u));
        } while (candidates_ac != 0);
    }

    uint32_t preferred = ctx->ac_current_queue[ac];
    uint32_t upper_mask = UINT32_MAX << (preferred & 31u);
    uint32_t busy = enabled | PP_TXQ_RESERVED_MASK;
    uint32_t free_queues = busy ^ PP_TXQ_ALL_MASK;

    if (busy == PP_TXQ_ALL_MASK)
        return PP_TXQ_NONE;

    uint32_t choices = free_queues & ~upper_mask;
    if (choices == 0)
        choices = free_queues & upper_mask;

    int index = 31 - __clzsi2(choices);
    upper_mask = UINT32_MAX << ((uint32_t)index & 31u);
    uint32_t lower_enabled = enabled & ~upper_mask;

    if (lower_enabled != 0) {
        selected = (uint8_t)((index - __clzsi2(lower_enabled) + 32) >> 1);
    } else {
        int delta = index - __clzsi2(enabled & upper_mask);
        int slot = (delta + 45) >> 1;
        if (delta + 44 > 30)
            slot -= 13;
        selected = (uint8_t)slot;
    }

    ppEnableQueue(selected, ifx, peer_id, tid, ac);
    return selected;
}
