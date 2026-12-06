/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern struct esf_buf *lmacGetTxFrame(uint8_t ac);
extern uint32_t ppCheckIsConnTraffic(struct esf_buf *frame);
extern int __ctzsi2(uint32_t value);

static uint32_t pp_list_has_conn_traffic(struct esf_buf *frame)
{
    while (frame != NULL) {
        if (ppCheckIsConnTraffic(frame) != 0)
            return 1;
        frame = PP_EBUF_NEXT(frame);
    }
    return 0;
}

/* Returns 1 while any queued or in-flight frame is connection traffic. */
uint32_t ppCheckTxConnTrafficIdle(void)
{
    for (uint8_t ac = 0; ac < PP_AC_NUM; ++ac) {
        struct esf_buf *frame = lmacGetTxFrame(ac);
        if (frame != NULL && ppCheckIsConnTraffic(frame) != 0)
            return 1;
    }

    const struct pp_txrx *const ctx = pTxRx;
    uint32_t enabled = ctx->queue_mask;

    while (enabled != 0) {
        const unsigned bit = (unsigned)__ctzsi2(enabled);
        const struct pp_txq *const q = &ctx->txq[bit];

        if (pp_list_has_conn_traffic(q->frames.first))
            return 1;

        struct esf_buf *const ampdu = q->ampdu;
        if (ampdu != NULL && ppCheckIsConnTraffic(ampdu) != 0)
            return 1;

        enabled &= ~(UINT32_C(1) << bit);
    }

    if (pp_list_has_conn_traffic(ctx->wait_txq[0].first))
        return 1;
    if (pp_list_has_conn_traffic(ctx->wait_txq[1].first))
        return 1;

    for (unsigned i = 0; i < 3u; ++i) {
        if (pp_list_has_conn_traffic(ctx->txq[i].frames.first))
            return 1;
    }

    return 0;
}
