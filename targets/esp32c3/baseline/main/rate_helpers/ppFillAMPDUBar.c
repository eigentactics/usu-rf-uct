/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/lmac.h"
#include "pp/pp.h"

/* Keep both copies as calls to the external memcpy symbol. */
extern void *bar_memcpy(void *, const void *, size_t) __asm__("memcpy");

/* Fill the BAR of the TID's access category for receiver addr1 and
   transmitter addr2, starting at sequence number seq; returns its esf_buf.
   A TID above 7 selects bar_frame[4], which pp_attach() leaves NULL. */
struct esf_buf *ppFillAMPDUBar(uint32_t tid, const uint8_t *addr1,
                               const uint8_t *addr2, uint32_t seq)
{
    uint32_t ac = pp_tid_to_ac(tid);
    struct esf_buf *const frame = pTxRx->bar_frame[ac];
    struct esf_txdesc *const txdesc = frame->txdesc;

    txdesc->word1 = (txdesc->word1 & UINT32_C(0xfffffff0)) | (tid & 15u);
    txdesc->word0 |= LMAC_TXDESC_BAR;

    struct pp_lldesc *const desc = frame->desc;
    uint32_t length_bits =
        ((uint32_t)frame->len & 0xfffu) << PP_LLDESC_LENGTH_SHIFT;
    struct pp_bar_frame *const bar = &bars[ac];

    desc->buf = (uint8_t *)&bar->frame_control;
    desc->ctrl |= PP_LLDESC_OWNER_MASK;
    desc->ctrl |= PP_LLDESC_EOF_MASK;
    desc->ctrl &= ~PP_LLDESC_SOSF_MASK;
    desc->ctrl = (desc->ctrl & ~PP_LLDESC_LENGTH_MASK) | length_bits;

    uint8_t *const fc1 = (uint8_t *)&bar->frame_control + 1;
    *fc1 = (uint8_t)(*fc1 & ~PP_FC1_RETRY);

    bar_memcpy(bar->ra, addr1, sizeof bar->ra);
    bar_memcpy(bar->ta, addr2, sizeof bar->ta);

    bar->bar_control = (uint16_t)((tid << 12) | PP_BAR_CTL_COMPRESSED);
    bar->start_seq = (uint16_t)(seq << 4);

    return frame;
}
