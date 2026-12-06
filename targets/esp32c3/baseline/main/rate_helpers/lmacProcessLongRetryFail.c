/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

extern void *our_tx_eb[12];

extern void wifi_assert(int, const char *, const char *, uint32_t);
extern int rcReachRetryLimit(void *);
extern void lmacDiscardFrameExchangeSequence(void *);
extern void lmacEndFrameExchangeSequence(void *, uint8_t, uint8_t);
extern void lmacRetryTxFrame(void *, void *);

/* This call site passes an EB pointer and tests the returned a0. */
extern int lmac_msdu_aged_abi(void *) __asm__("lmacMSDUAged");

void lmacProcessLongRetryFail(void *context, uint8_t retry_exchange,
                              uint8_t use_global_eb)
{
    struct lmac_ac *ac = context;
    struct esf_buf *eb = use_global_eb ? our_tx_eb[0] : ac->frame;
    uint8_t count = ac->long_retry;
    uint8_t limit = lmacConfMib.long_retry_limit;

    if (count < limit) {
        ++count;
        ac->long_retry = count;
    }

    if (count >= limit)
        ac->cw_current = ac->cw_min;
    else if (ac->cw_current < ac->cw_max)
        ++ac->cw_current;

    struct esf_txdesc *desc = eb->txdesc;
    ++desc->long_retry;
    if (!retry_exchange)
        ++desc->rate_attempts;

    uint8_t state = ac->state;
    wifi_assert(state == LMAC_AC_STATE_TRANSMITTING ||
                state == LMAC_AC_STATE_TXOP,
                "lmac.c", "lmacProcessLongRetryFail", 1863);

    if (rcReachRetryLimit(eb->txdesc) ||
        eb->txdesc->long_retry >= lmacConfMib.long_retry_limit ||
        lmac_msdu_aged_abi(eb)) {
        ac->state = LMAC_AC_STATE_ERROR;
        if (retry_exchange)
            lmacDiscardFrameExchangeSequence(ac);
        else if (!use_global_eb)
            lmacEndFrameExchangeSequence(ac, 1, 0);
        return;
    }

    if (retry_exchange) {
        wifi_assert(ac->state == LMAC_AC_STATE_TRANSMITTING,
                    "lmac.c", "lmacProcessLongRetryFail", 1910);
        ac->state = LMAC_AC_STATE_RETRY_FRAME;
        lmacRetryTxFrame(ac, 0);
        return;
    }

    uint32_t flags = eb->txdesc->word0;
    if (!(flags & (LMAC_TXDESC_AMPDU | LMAC_TXDESC_NO_RETRY_MARK))) {
        lmac_mark_retry(eb, flags);
    } else if (flags & LMAC_TXDESC_AMPDU) {
        do {
            lmac_mark_retry(eb, eb->txdesc->word0);
            eb = eb->free_next;
        } while (eb);
    }

    if (!use_global_eb)
        lmacEndFrameExchangeSequence(ac, 1, 1);
}
