/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern void GetAccess(uint32_t ac);
extern void lmacAdjustTimestamp(struct esf_buf *);

/* Take the next frame of a software queue: its pending AMPDU first, else
   the head of its frame list. */
struct esf_buf *ppGetTxframe(uint32_t index)
{
    /* 802.11 UP-to-AC: tids 0-7 to the LMAC access categories. */
    static const uint8_t tid_to_ac[8] = {2, 3, 3, 2, 1, 1, 0, 0};
    uint8_t tid = pTxRx->txq[index].tid;

    GetAccess(tid < 8u ? tid_to_ac[tid] : 4u);

    struct pp_txq *const q = &pTxRx->txq[index];
    if (q->ampdu_paused != 0u)
        return NULL;

    struct esf_buf *frame = q->ampdu;
    if (frame != NULL)
        return frame;

    frame = q->frames.first;
    if (frame == NULL)
        return NULL;

    struct esf_buf *const next = PP_EBUF_NEXT(frame);
    q->frames.first = next;
    if (next == NULL)
        q->frames.last = &q->frames.first;

    PP_EBUF_NEXT(frame) = NULL;
    lmacAdjustTimestamp(frame);
    return frame;
}
