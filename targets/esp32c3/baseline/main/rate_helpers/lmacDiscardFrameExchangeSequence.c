/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/pp.h"

extern void wifi_assert(int, const char *, const char *, uint32_t);
extern void ppRecordBarRRC(void *, void *);
extern void ppResortTxAMPDU(void *);
extern void ppRecycleAmpdu(void *, uint32_t);
extern void lmacDiscardMSDU(void *, void *, uint8_t, uint8_t);

void lmacDiscardFrameExchangeSequence(void *arg)
{
    struct lmac_ac *ac = arg;
    struct esf_buf *eb = ac->frame;

    wifi_assert(ac->state == LMAC_AC_STATE_ERROR,
                "lmac.c", "lmacDiscardFrameExchangeSequence", 815);
    ac->state = LMAC_AC_STATE_IDLE;

    const struct esf_txdesc *desc = eb->txdesc;
    ac->frame = NULL;

    uint32_t flags = desc->word0;
    if (flags & ESF_TXDESC_HDR_ONLY) {
        uintptr_t tid = PP_TXDESC_QUEUE(desc->word4);
        uint8_t rrc = (uint8_t)(desc->rate_attempts + 2u);
        ppRecordBarRRC((void *)tid, (void *)(uintptr_t)rrc);

        desc = eb->txdesc;
        tid = PP_TXDESC_QUEUE(desc->word4);
        ppResortTxAMPDU((void *)tid);
    } else if (flags & LMAC_TXDESC_AMPDU) {
        ppRecycleAmpdu(eb, 1);
    } else {
        uint8_t reason;
        if (desc->short_retry >= lmacConfMib.short_retry_limit)
            reason = 2;
        else if (desc->long_retry >= lmacConfMib.long_retry_limit)
            reason = 3;
        else
            reason = 4;

        lmacDiscardMSDU(ac, eb, reason, 1);
    }
}
