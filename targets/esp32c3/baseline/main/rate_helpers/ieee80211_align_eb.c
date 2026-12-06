/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"

void ieee80211_align_eb(struct net80211_ebuf *eb, uint32_t adjustment)
{
    volatile struct net80211_lldesc *desc = eb->desc;
    uint32_t len = eb->hdr_len;

    desc->buf -= adjustment;

    len += eb->len;
    uint32_t len_field = (len & LLDESC_SIZE_M) << LLDESC_LENGTH_S;

    desc->ctrl |= LLDESC_OWNER;
    desc->ctrl |= LLDESC_EOF;
    desc->ctrl &= ~LLDESC_SOSF;
    desc->ctrl = (desc->ctrl & ~LLDESC_LENGTH_M) | len_field;
}
