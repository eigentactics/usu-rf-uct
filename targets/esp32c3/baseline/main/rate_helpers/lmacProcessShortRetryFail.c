/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

extern void *our_tx_eb[12];

extern void wifi_assert(int, const char *, const char *, uint32_t);
extern int rcReachRetryLimit(void *);
extern int lmacMSDUAged(void *);
extern int lmacIsLongFrame(void *);
extern void lmacEndRetryAMPDUFail(void *, void *);
extern void lmacDiscardFrameExchangeSequence(void *);
extern void lmacEndFrameExchangeSequence(void *, uint8_t, uint8_t);
extern void lmacRetryTxFrame(void *, uint8_t);

void lmacProcessShortRetryFail(void *context, uint8_t arg1,
                               uint8_t arg2, uint8_t arg3)
{
    struct lmac_ac *ac = context;
    struct esf_buf *frame = (arg3 && !arg2 && !arg1)
                          ? our_tx_eb[0] : ac->frame;

    wifi_assert(frame != NULL, "lmac.c", "lmacProcessShortRetryFail", 1613);

    uint8_t count = ac->short_retry;
    uint8_t limit = lmacConfMib.short_retry_limit;
    if (count < limit) {
        ++count;
        ac->short_retry = count;
    }

    if (count >= limit)
        ac->cw_current = ac->cw_min;
    else if (ac->cw_current < ac->cw_max)
        ++ac->cw_current;

    struct esf_txdesc *retry = frame->txdesc;
    ++retry->short_retry;
    if (!arg1 && !arg2)
        ++retry->rate_attempts;

    uint8_t state = ac->state;
    wifi_assert(state == LMAC_AC_STATE_TRANSMITTING ||
                state == LMAC_AC_STATE_TXOP,
                "lmac.c", "lmacProcessShortRetryFail", 1650);

    if (rcReachRetryLimit(frame->txdesc) ||
        frame->txdesc->short_retry >= lmacConfMib.short_retry_limit ||
        lmacMSDUAged(frame))
        goto retry_failed;

    uint32_t flags = frame->txdesc->word0;
    if (flags & UINT32_C(0x10000000))
        goto retry_failed;

    if (arg1) {
        wifi_assert(ac->state == LMAC_AC_STATE_TRANSMITTING,
                    "lmac.c", "lmacProcessShortRetryFail", 1721);
        ac->state = LMAC_AC_STATE_RETRY_FRAME;
        lmacRetryTxFrame(ac, 0);
        return;
    }

    if (!arg2) {
        if (!(flags & (LMAC_TXDESC_AMPDU | ESF_TXDESC_HDR_ONLY |
                       LMAC_TXDESC_NO_RETRY_MARK))) {
            lmac_mark_retry(frame, flags);
        } else if (flags & LMAC_TXDESC_AMPDU) {
            do {
                lmac_mark_retry(frame, frame->txdesc->word0);
                frame = frame->free_next;
            } while (frame != NULL);
        }
        if (arg3)
            return;
    }

    lmacEndFrameExchangeSequence(ac, 1, 1);
    return;

retry_failed:
    retry = frame->txdesc;
    if ((retry->word0 & (LMAC_TXDESC_AMPDU | UINT32_C(0x00000100))) ==
        (LMAC_TXDESC_AMPDU | UINT32_C(0x00000100))) {
        retry->rate_attempts = lmacIsLongFrame(frame)
                             ? lmacConfMib.rts_long_ampdu
                             : lmacConfMib.rts_short_ampdu;
        ac->frame = NULL;
        lmacEndRetryAMPDUFail(ac, frame);
        return;
    }

    ac->state = LMAC_AC_STATE_ERROR;
    if (arg1)
        lmacDiscardFrameExchangeSequence(ac);
    else if (!arg3 || arg2)
        lmacEndFrameExchangeSequence(ac, 1, 0);
}
