/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern uint32_t lmacIsIdle(uint8_t ac);
extern int __ctzsi2(uint32_t value);
extern void ppDisableQueue(uint8_t queue, uint8_t ac);

/* Returns 1 while any LMAC queue or software queue still holds a frame;
   enabled queues found empty are disabled on the way. */
uint32_t ppCheckTxIdle(void)
{
    for (uint8_t ac = 0; ac < PP_AC_NUM; ++ac) {
        if (lmacIsIdle(ac) == 0)
            return 1;
    }

    for (;;) {
        const struct pp_txrx *const ctx = pTxRx;
        uint32_t enabled = ctx->queue_mask;

        if (enabled == 0) {
            if (ctx->txq[0].frames.first != NULL ||
                ctx->txq[1].frames.first != NULL ||
                ctx->txq[2].frames.first != NULL ||
                ctx->wait_txq[0].first != NULL)
                return 1;

            return ctx->wait_txq[1].first != NULL;
        }

        uint32_t queue = (uint32_t)__ctzsi2(enabled);
        const struct pp_txq *const q = &ctx->txq[queue];

        if (q->frames.first != NULL || q->ampdu != NULL)
            return 1;

        ppDisableQueue((uint8_t)queue, pp_tid_to_ac(q->tid));
    }
}
