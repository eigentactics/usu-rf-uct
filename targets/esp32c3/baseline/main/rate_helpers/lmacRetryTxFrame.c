/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/pp.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void rcGetRate(void *, void *);
extern void ppCalFrameTimes(void *);
extern void lmacTxFrame(void *, uint8_t);
extern void lmacDiscardAgedMSDU(void *, void *, uint8_t);
extern void ppRecycleAmpdu(void *, uint32_t);

/* TX descriptor word 0 bit 6: ppCalFrameTimes() recomputes the duration. */
#define LMAC_TXDESC_CALC_DURATION 0x00000040u

void lmacRetryTxFrame(void *arg, uint8_t retry_arg)
{
    struct lmac_ac *ac = arg;
    struct esf_buf *frame = ac->frame;
    struct esf_txdesc *tx_info = frame->txdesc;
    uint8_t *header = frame->desc->buf;
    uint32_t flags = tx_info->word0;

    if (flags & LMAC_TXDESC_DISCARD) {
        ac->frame = NULL;
        ac->state = LMAC_AC_STATE_IDLE;

        wifi_log(6, 64, 3, "discard flag");

        if (frame->txdesc->word0 & LMAC_TXDESC_AMPDU)
            ppRecycleAmpdu(frame, 1);
        else
            lmacDiscardAgedMSDU(ac, frame, 1);
        return;
    }

    if (retry_arg != 0 || ac->reserved_13[0] != 0)
        return;

    if (ac->reserved_13[2] != 0) {
        ac->reserved_13[2] = 0;
        ac->reserved_13[0] = 0;
    }

    if (flags & PP_TXDESC_PREFIXED)
        header += 8;

    rcGetRate(frame->trc, tx_info);

    frame = ac->frame;
    if (frame->txdesc->word0 & LMAC_TXDESC_CALC_DURATION) {
        struct net80211_frame *wh = (struct net80211_frame *)header;

        ppCalFrameTimes(frame);
        wh->duration = ac->frame->txdesc->duration;
    }

    uint8_t queue = ac->ac;
    lmacTxFrame(ac->frame, queue);
}
