/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/pp.h"

extern int trc_isTxAmpduOperational(void *);

/* Alternate C names describe the RV32 argument registers at these call sites. */
extern void record_bar_rrc(uint32_t, uint32_t) __asm__("ppRecordBarRRC");
extern void fill_ampdu_bar(uint32_t, void *, void *, uint32_t)
    __asm__("ppFillAMPDUBar");
extern void resend_bar(uint32_t, uint32_t) __asm__("ppReSendBar");
extern void regress_ampdu(void *, uint32_t) __asm__("ppRegressAmpdu");

void lmacEndRetryAMPDUFail(void *ac_arg, void *eb_arg)
{
    struct lmac_ac *ac = ac_arg;
    struct esf_buf *eb = eb_arg;

    ac->state = LMAC_AC_STATE_IDLE;

    if (trc_isTxAmpduOperational(eb->trc) != 0) {
        struct esf_txdesc *desc = eb->txdesc;
        struct net80211_frame *wh = esf_buf_wh(eb, desc->word0);

        record_bar_rrc(PP_TXDESC_QUEUE(desc->word4), 1u);

        desc = eb->txdesc;
        uint32_t seq = (uint32_t)wh->seq_ctrl >> 4;
        fill_ampdu_bar(desc->word1 & 15u, wh->addr1, wh->addr2, seq);

        desc = eb->txdesc;
        uint32_t queue = PP_TXDESC_QUEUE(desc->word4);
        resend_bar(desc->word1 & 15u, queue);
    } else {
        regress_ampdu(eb, 1u);
    }

    ac->reserved_19[0] = 8;
}
