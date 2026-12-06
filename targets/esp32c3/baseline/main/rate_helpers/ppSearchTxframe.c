/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern void ppSelectNextQueue(uint32_t ac);
extern struct esf_buf *ppGetTxframe(uint32_t index);
extern int __ctzsi2(uint32_t value);

/* The access category ppSearchTxframe() serves from reserved queue 2. */
#define PP_AC_RESERVED 4u

/* Take the next frame for an access category, round-robin over its enabled
   queues from its cursor; best effort first drains reserved queues 0, 1. */
struct esf_buf *ppSearchTxframe(uint32_t ac)
{
    if (ac == PP_AC_RESERVED)
        return ppGetTxframe(2u);

    ppSelectNextQueue(ac);

    struct pp_txrx *ctx = pTxRx;
    uint32_t start = ctx->ac_current_queue[ac];
    uint32_t shift = start & 31u;

    if (ac == 0u) {
        if (((ctx->ac_queue_mask[0] >> shift) & 1u) == 0u ||
            ctx->txq[start].served == 0u) {
            struct esf_buf *frame = ppGetTxframe(0u);
            if (frame != NULL)
                return frame;

            frame = ppGetTxframe(1u);
            if (frame != NULL)
                return frame;
        }
    }

    uint32_t mask = pTxRx->ac_queue_mask[ac];
    uint32_t upper = UINT32_MAX << shift;
    uint32_t pending = mask & upper;

    for (unsigned pass = 0; pass < 2u; ++pass) {
        while (pending != 0u) {
            uint32_t index = (uint32_t)__ctzsi2(pending);
            uint8_t slot = (uint8_t)index;
            struct esf_buf *const frame = ppGetTxframe(slot);

            if (frame != NULL) {
                ctx = pTxRx;
                ctx->ac_current_queue[ac] = slot;
                ctx->txq[index].served = 1u;
                return frame;
            }

            pending &= ~(UINT32_C(1) << (index & 31u));
        }

        pending = mask & ~upper;
    }

    return NULL;
}
