/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/lmac.h"

/* Byte-wise halfword reads, as this body has always made them. */
static uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

/* A frame longer than the RTS threshold: hdr_len + len, the same sum
   trc_NeedRTS() compares. */
int lmacIsLongFrame(void *frame)
{
    const uint8_t *eb = frame;
    uint32_t length = load_le16(eb + offsetof(struct esf_buf, hdr_len)) +
                      load_le16(eb + offsetof(struct esf_buf, len));
    uint32_t threshold = load_le16((const uint8_t *)&lmacConfMib.rts_threshold);

    return length > threshold;
}
