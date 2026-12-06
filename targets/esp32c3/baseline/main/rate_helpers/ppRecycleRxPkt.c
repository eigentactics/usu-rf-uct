/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wDev_AppendRxBlocks(struct pp_lldesc *, struct pp_lldesc *, uint32_t);
extern uint32_t esf_buf_recycle(struct esf_buf *);

/* esf_buf.type of an RX buffer whose DMA blocks go back to the RX ring. */
#define PP_EBUF_TYPE_RX_BLOCKS 6u

/* Return an RX buffer: restore its first block's data pointer, hand the
   DMA blocks back to wDev (asserting the block size), then recycle it. */
uint32_t ppRecycleRxPkt(struct esf_buf *buf)
{
    volatile struct esf_buf *const vbuf = buf;
    uint8_t *const data = vbuf->data;
    struct pp_lldesc *const blocks = vbuf->desc;
    volatile struct pp_lldesc *const first = blocks;

    first->buf = data;

    if (vbuf->type == PP_EBUF_TYPE_RX_BLOCKS) {
        const uint32_t size = first->ctrl & PP_LLDESC_SIZE_MASK;
        const uint32_t expected = ((volatile struct pp_txrx *)pTxRx)->rx_block_size;

        if (size != expected) {
            wifi_log(6u, 2048u, 1u, "%s %u\n", "pp.c", 1110);
            for (;;) {
            }
        }

        const uint32_t count = vbuf->desc_count;
        struct pp_lldesc *const last = vbuf->desc_last;
        wDev_AppendRxBlocks(blocks, last, count);
    }

    return esf_buf_recycle(buf);
}
