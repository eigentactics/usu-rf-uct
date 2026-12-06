/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

#include "pp/hal_mac.h"
#include "pp/lmac.h"
#include "pp/pp.h"

extern void wifi_assert(int, const char *, const char *, uint32_t);
extern uint32_t hal_mac_tx_get_blockack(uint32_t, void *);
extern void ppRecordBarRRC(void *, void *);
extern void ppResortTxAMPDU(void *);
extern void ppRecycleAmpdu(void *, uint32_t);
extern void ppReSendBar(void *, void *);
extern int trc_isTxAmpduOperational(void *);
extern void lmacRecycleMPDU(void *, void *, uint8_t);
extern void lmacRetryTxFrame(void *, void *);
extern int lmacIsLongFrame(void *);
extern void lmacEndRetryAMPDUFail(void *, void *);

/* RV32 call-site signatures where the callee prototypes differ. */
extern void discard_msdu_abi(void *, void *, uint32_t, uint32_t)
    __asm__("lmacDiscardMSDU");
extern uint32_t tx_is_cbw40_abi(uint32_t)
    __asm__("hal_mac_tx_is_cbw40");
extern void update_bitmap_abi(uint32_t, uint32_t, uint32_t, uint32_t,
                              uint32_t)
    __asm__("ppTxqUpdateBitmap");
extern void regress_ampdu_abi(void *, uint32_t)
    __asm__("ppRegressAmpdu");

static inline void *index_arg(uint32_t n)
{
    return (void *)(uintptr_t)n;
}

void lmacEndFrameExchangeSequence(void *instance, uint8_t result,
                                  uint8_t retry)
{
    struct lmac_ac *ac = instance;
    uint8_t state = ac->state;
    struct esf_buf *eb;
    struct esf_txdesc *desc;
    uint32_t flags;

    if (retry != 0) {
        wifi_assert(state == LMAC_AC_STATE_TRANSMITTING ||
                    state == LMAC_AC_STATE_TXOP,
                    "lmac.c", "lmacEndFrameExchangeSequence", 1243);

        if (result != 0) {
            eb = ac->frame;
            desc = eb->txdesc;
            if (desc->word0 & LMAC_TXDESC_AMPDU) {
                uint8_t attempts = desc->rate_attempts;
                if (attempts >= lmacConfMib.rts_long_ampdu &&
                    (lmacIsLongFrame(eb) || attempts >= lmacConfMib.rts_short_ampdu)) {
                    lmacEndRetryAMPDUFail(ac, eb);
                    return;
                }
            }
        }

        ac->state = LMAC_AC_STATE_RETRY;
        lmacRetryTxFrame(ac, NULL);
        ac->reserved_19[0] = result != 0 ? 7 : 5;
        return;
    }

    if (state == LMAC_AC_STATE_ERROR) {
        ac->state = LMAC_AC_STATE_IDLE;
        eb = ac->frame;
        if (result == 0) {
            wifi_assert(eb != NULL,
                        "lmac.c", "lmacEndFrameExchangeSequence", 1162);
        }
        ac->reserved_19[0] = result != 0 ? 10 : 9;

        desc = eb->txdesc;
        flags = desc->word0;
        if (flags & ESF_TXDESC_HDR_ONLY) {
            ppRecordBarRRC(index_arg(PP_TXDESC_QUEUE(desc->word4)),
                           index_arg((uint8_t)(desc->rate_attempts + 2u)));
            desc = eb->txdesc;
            ppResortTxAMPDU(index_arg(PP_TXDESC_QUEUE(desc->word4)));
        } else if (flags & LMAC_TXDESC_AMPDU) {
            ppRecycleAmpdu(eb, 1);
        } else {
            uint32_t idle = ac->state == LMAC_AC_STATE_IDLE;
            uint32_t reason;
            if (desc->short_retry >= lmacConfMib.short_retry_limit)
                reason = 2;
            else if (desc->long_retry >= lmacConfMib.long_retry_limit)
                reason = 3;
            else
                reason = 4;
            discard_msdu_abi(ac, eb, reason, idle);
        }
        return;
    }

    if (state != LMAC_AC_STATE_COMPLETE) {
        wifi_assert(0, "lmac.c", "lmacEndFrameExchangeSequence", 1240);
        return;
    }

    eb = ac->frame;
    ac->state = LMAC_AC_STATE_IDLE;
    wifi_assert(eb != NULL, "lmac.c", "lmacEndFrameExchangeSequence", 1194);
    eb = ac->frame;
    desc = eb->txdesc;
    flags = desc->word0;

    if (flags & LMAC_TXDESC_BAR) {
        struct hal_mac_blockack ba = {0};
        uint32_t q;
        uint32_t bar_rrc;

        ba.tid = (uint8_t)(desc->word1 & 15u);
        (void)hal_mac_tx_get_blockack(ac->ac, &ba);

        desc = ac->frame->txdesc;
        flags = desc->word0;
        q = PP_TXDESC_QUEUE(desc->word4);
        if (flags & ESF_TXDESC_HDR_ONLY) {
            bar_rrc = (uint8_t)(desc->rate_attempts + 1u);
        } else {
            uint32_t hwq = ac->ac;
            struct pp_txrx *txrx = pTxRx;
            uint32_t cbw40 = tx_is_cbw40_abi(hwq);

            desc = ac->frame->txdesc;
            txrx->txq[q].ampdu_cbw40 = (uint8_t)cbw40;
            q = PP_TXDESC_QUEUE(desc->word4);
            bar_rrc = 0;
        }

        update_bitmap_abi(q, ba.sequence, ba.bitmap_lo, ba.bitmap_hi, bar_rrc);

        eb = ac->frame;
        desc = eb->txdesc;
        if ((desc->word0 & LMAC_TXDESC_DISCARD) &&
            eb->type != ESF_BUF_TYPE_HDR_ONLY)
            ppRecycleAmpdu(eb, 1);
        else
            ppResortTxAMPDU(index_arg(PP_TXDESC_QUEUE(desc->word4)));

        ac->reserved_19[0] = 1;
        return;
    }

    if (flags & LMAC_TXDESC_AMPDU) {
        int operational;

        wifi_assert(0, "lmac.c", "lmacEndFrameExchangeSequence", 1225);
        ac->reserved_19[0] = 2;
        eb = ac->frame;
        operational = trc_isTxAmpduOperational(eb->trc);
        eb = ac->frame;

        if (operational) {
            desc = eb->txdesc;
            ppReSendBar(index_arg(desc->word1 & 15u),
                        index_arg(PP_TXDESC_QUEUE(desc->word4)));
        } else {
            regress_ampdu_abi(eb, 1);
        }
        return;
    }

    ac->reserved_19[0] = 3;
    lmacRecycleMPDU(ac, eb, 1);
}
