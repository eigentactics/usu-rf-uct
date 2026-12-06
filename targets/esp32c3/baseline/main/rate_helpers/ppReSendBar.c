/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/mac_regs.h"
#include "pp/pp.h"

extern void rcGetRate(void *node, struct esf_txdesc *txdesc);
extern uint32_t lmacTxFrame(struct esf_buf *frame, uint32_t ac);

/* Resend the BAR of the given TID's access category for software queue
   `queue`. A TID above 7 selects bar_frame[4], which pp_attach() leaves
   NULL, and bars[] has no fifth entry. */
uint32_t ppReSendBar(uint32_t tid, uint32_t queue)
{
    uint32_t ac = pp_tid_to_ac(tid);
    struct esf_buf *const frame = pTxRx->bar_frame[ac];
    struct esf_txdesc *txdesc = frame->txdesc;

    txdesc->word1 = (uint8_t)txdesc->word1;
    PP_TXDESC_WORD4(txdesc) =
        (PP_TXDESC_WORD4(txdesc) & 0xff0fffffu) | ((queue & 15u) << 20);

    uint32_t timestamp = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    void *node = PP_EBUF_NODE(frame);
    txdesc->timestamp = timestamp;
    rcGetRate(node, txdesc);

    struct pp_lldesc *const desc = frame->desc;
    uint32_t length = frame->len;
    desc->buf = (uint8_t *)&bars[ac].frame_control;
    desc->ctrl |= PP_LLDESC_OWNER_MASK;
    desc->ctrl |= PP_LLDESC_EOF_MASK;
    desc->ctrl &= ~PP_LLDESC_SOSF_MASK;
    desc->ctrl = (desc->ctrl & ~PP_LLDESC_LENGTH_MASK)
               | ((length & 0xfffu) << PP_LLDESC_LENGTH_SHIFT);

    txdesc = frame->txdesc;
    return lmacTxFrame(frame, (txdesc->word1 >> 4) & 15u);
}
