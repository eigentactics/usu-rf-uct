/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/pp.h"

extern void wifi_assert(int, const char *, const char *, uint32_t);
extern void lmacRecycleMPDU(void *, void *, uint8_t);
extern void lmacReleaseTxopQueue(uint8_t);

/* The call site passes a second argument pointing to a 32-bit output word.
 * Bind that ABI directly to the external symbol, without a C wrapper.
 */
extern uint32_t get_txq_pmd_with_output(uint32_t, uint32_t *)
    __asm__("hal_mac_get_txq_pmd");


int lmacProcessTxopQComplete(void *context, uint32_t queue)
{
    struct lmac_ac *ac = context;
    uint32_t pmd = 0;
    (void)get_txq_pmd_with_output(queue, &pmd);

    struct esf_buf *frame = ac->frame;
    struct esf_txdesc *desc = frame->txdesc;
    /* Frames the hardware completed from this TXOP queue. */
    const uint32_t completed = pmd >> 28;
    const uint32_t tid = PP_TXDESC_QUEUE(desc->word4);

    if (completed != 0) {
        struct esf_buf *next = frame->free_next;
        desc->ack_snr = 127;
        lmacRecycleMPDU(ac, frame, 0);

        for (uint32_t i = 1; i < completed; ++i) {
            wifi_assert(1, "lmac.c", "lmacProcessTxopQComplete", 554);
            frame = next;
            desc = frame->txdesc;
            next = frame->free_next;
            desc->ack_snr = 127;
            lmacRecycleMPDU(ac, frame, 0);
        }
        ac->frame = next;
    }

    wifi_assert(ac->frame != 0,
                "lmac.c", "lmacProcessTxopQComplete", 562);

    frame = ac->frame;
    desc = frame->txdesc;
    if ((desc->word0 & 128u) != 0)
        return (int)completed;

    if (completed < ac->txop_frame_count) {
        /* Return the frames behind the current one to the head of their
           software queue. */
        struct esf_buf *head = frame->free_next;
        frame->free_next = NULL;
        wifi_assert(head != 0,
                    "lmac.c", "lmacProcessTxopQComplete", 567);

        struct esf_buf *tail = head;
        struct esf_buf *next;
        while ((next = tail->free_next) != 0)
            tail = next;

        struct pp_txq *txq = &pTxRx->txq[tid];
        struct esf_buf *old_head = txq->frames.first;
        tail->free_next = old_head;
        if (old_head == 0)
            txq->frames.last = &tail->free_next;
        txq->frames.first = head;
    }

    frame = ac->frame;
    desc = frame->txdesc;
    lmacReleaseTxopQueue((uint8_t)((desc->word1 >> 4) & 15u));
    ac->txop_frame_count = 0;

    return (int)completed;
}
