/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

extern void *our_tx_eb[12];

extern void wifi_assert(int, const char *, const char *, uint32_t);
extern int lmacProcessTxopQComplete(void *, uint32_t);
extern void lmacProcessLongRetryFail(void *, void *, uint32_t, uint32_t);
extern void lmacProcessShortRetryFail(void *, void *, uint32_t, uint32_t);

void lmacProcessAckTimeout(uint8_t queue, uint32_t status)
{
    wifi_assert(queue != 10u, "lmac.c", "lmacProcessAckTimeout", 1945u);

    uint32_t ac_index = queue;
    if (queue == 10u) {
        const struct esf_buf *global_eb = our_tx_eb[0];
        ac_index = (global_eb->txdesc->word1 >> 4) & 15u;
    }

    wifi_assert(ac_index < LMAC_AC_NUM, "lmac.c", "lmacProcessAckTimeout", 1948u);

    struct lmac_ac *ac = (struct lmac_ac *)(our_instances_ptr +
                         sizeof(struct lmac_ac) * ac_index);
    const struct esf_buf *eb = status == 0u ? ac->frame : our_tx_eb[0];

    wifi_assert(eb != NULL, "lmac.c", "lmacProcessAckTimeout", 1959u);

    int txop_complete = 0;
    if (ac->txop_queue < LMAC_TXOP_QUEUE_NUM)
        txop_complete = lmacProcessTxopQComplete(ac, queue);

    if ((eb->txdesc->word0 & 0x100u) != 0u) {
        if (txop_complete != 0)
            ac->long_retry = 0u;

        uint8_t value = ac->cw_min;
        ac->short_retry = 0u;
        ac->cw_current = value;

        /*
         * The tail call sets a0–a2 but leaves caller-clobbered a3
         * unspecified. Zero fills the fourth parameter.
         */
        lmacProcessLongRetryFail(ac, NULL, status, 0u);
        return;
    }

    if (txop_complete != 0) {
        uint8_t value = ac->cw_min;
        ac->short_retry = 0u;
        ac->cw_current = value;
    }

    lmacProcessShortRetryFail(ac, NULL, 0u, status);
}
