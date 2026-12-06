/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

/* Link `tail` after the AMPDU's last frame `first`, chaining its data
   descriptor behind the previous one. */
void ppAdd2AMPDUTail(struct esf_buf *first, struct esf_buf *tail)
{
    struct pp_lldesc *const link = first->desc_last;
    struct pp_lldesc *const desc = tail->desc;

    PP_EBUF_NEXT(first) = tail;
    link->next = desc;
    PP_EBUF_NEXT(tail) = NULL;
}
