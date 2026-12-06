/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

/* Unlink `buf`, which follows `prev` in an AMPDU, from both the frame list
   and the data descriptor chain. */
void ppSubFromAMPDU(struct esf_buf *prev, struct esf_buf *buf)
{
    struct pp_lldesc *const src = buf->desc_last;
    struct pp_lldesc *const dst = prev->desc_last;

    dst->next = src->next;
    src->next = NULL;

    PP_EBUF_NEXT(prev) = PP_EBUF_NEXT(buf);
    PP_EBUF_NEXT(buf) = NULL;
}
