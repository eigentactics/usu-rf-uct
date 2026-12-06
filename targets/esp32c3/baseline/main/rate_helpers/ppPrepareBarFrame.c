/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern struct esf_buf *esf_buf_alloc(uint32_t, uint32_t, uint32_t);
extern void *rc_get_trc_by_index(uint32_t ifx, uint32_t index);
extern void rcGetSched(void *trc, struct esf_txdesc *txdesc);
extern void ppCalFrameTimes(struct esf_buf *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* BlockAckReq length: frame control through starting sequence control. */
#define PP_BAR_LEN 24u

/* Allocate a header-only esf_buf for the access category's BAR and point
   it at bars[ac]. */
struct esf_buf *ppPrepareBarFrame(uint32_t ac)
{
    struct esf_buf *const frame = esf_buf_alloc(0, ESF_BUF_TYPE_HDR_ONLY, 0);
    if (frame == NULL) {
        wifi_log(6, 64, 2, "bar eb fail\n");
        return NULL;
    }

    frame->len = PP_BAR_LEN;

    struct pp_bar_frame *const bar = &bars[ac];
    frame->desc = &bar->desc;
    bar->desc.ctrl = (bar->desc.ctrl & ~PP_LLDESC_SIZE_MASK) | PP_BAR_LEN;

    struct esf_txdesc *txdesc = frame->txdesc;
    frame->desc_last = &bar->desc;
    frame->desc_count = 1;

    txdesc->word1 = (txdesc->word1 & UINT32_C(0xffffff0f)) | ((ac & 15u) << 4);

    /* Retail sets a1 = 0 too: the station interface's index-0 trc. */
    void *const trc = rc_get_trc_by_index(0, 0);
    txdesc = frame->txdesc;
    PP_EBUF_NODE(frame) = trc;
    rcGetSched(trc, txdesc);
    ppCalFrameTimes(frame);

    uint32_t length = frame->len;
    bar->reserved_c = (bar->reserved_c & UINT32_C(0x1fffc000)) |
                      (length & UINT32_C(0x3fff));
    bar->reserved_10 = 0;
    bar->frame_control = PP_FC_BAR;

    return frame;
}
