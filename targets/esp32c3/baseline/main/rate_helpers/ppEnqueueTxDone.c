/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Returns the new tail link, or the frame when it is not queued (the
   retail a0). A NULL frame asserts. */
uint32_t ppEnqueueTxDone(struct esf_buf *buf)
{
    if (buf == NULL) {
        wifi_log(6u, 2048u, 1u, "%s %u\n", "pp.c", 3596u);
        for (;;) {
        }
    }

    struct esf_txdesc *const txdesc = buf->txdesc;
    volatile struct pp_txrx *const ctx = pTxRx;
    const uint32_t flags = *(const volatile uint32_t *)&txdesc->word0;

    if ((flags & ESF_TXDESC_NO_TXDONE) != 0u) {
        ctx->reserved_1f = (uint8_t)(ctx->reserved_1f - 1u);
        return (uint32_t)(uintptr_t)buf;
    }

    struct esf_buf **const old_tail = ctx->txdone_q.last;
    const uintptr_t link = (uintptr_t)&PP_EBUF_NEXT(buf);

    *(struct esf_buf *volatile *)link = NULL;
    *(struct esf_buf *volatile *)old_tail = buf;
    ctx->txdone_q.last = (struct esf_buf **)link;

    return (uint32_t)link;
}
