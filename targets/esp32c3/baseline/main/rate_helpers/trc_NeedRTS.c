/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "pp/lmac.h"

/* lmacConfMib as the unsized byte view this body has always read. */
extern uint8_t trc_rts_mib[] __asm__("lmacConfMib");

/*
 * RTS threshold by the TX descriptor's rate, for the frame's hdr_len + len
 * bytes; other rates use lmacConfMib.rts_threshold.
 */
int trc_NeedRTS(const struct esf_buf *eb)
{
    const unsigned rate = ((const uint8_t *)eb->txdesc)[offsetof(struct esf_txdesc, rate)];
    const uint32_t length = (uint32_t)eb->hdr_len + eb->len;
    uint16_t mib_rts;
    memcpy(&mib_rts, trc_rts_mib + offsetof(struct lmac_conf_mib, rts_threshold), sizeof mib_rts);

    switch (rate) {
    case 0:
        return length >= 626;
    case 1:
    case 5:
        return length >= 1001;
    case 2:
        return length >= 701;
    case 3:
        return length >= 1121;
    case 4:
        break;
    default:
        if (rate <= 25) {
            const unsigned index = rate - 6;
            const uint32_t bit = UINT32_C(1) << index;

            if (bit & UINT32_C(0x80812))
                return length >= 1121;
            if (bit & UINT32_C(0x40421))
                return length >= 701;
            if (index == 9)
                return length >= 1051;
        }
        break;
    }

    return length > mib_rts;
}
