/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

extern void wifi_assert(int, const char *, const char *, uint32_t);
extern int lmacProcessTxopQComplete(void *, uint32_t);
extern int lmacIsLongFrame(void *);
extern void lmacEndFrameExchangeSequence(void *, uint8_t, uint8_t);

void lmacProcessTxSuccess(uint8_t ac, uint32_t status)
{
    wifi_assert(ac < LMAC_AC_NUM, "lmac.c", "lmacProcessTxSuccess", 684);

    struct lmac_ac *instance = (struct lmac_ac *)(our_instances_ptr +
                               (uint32_t)ac * sizeof(struct lmac_ac));

    if (instance->txop_queue < LMAC_TXOP_QUEUE_NUM)
        (void)lmacProcessTxopQComplete(instance, ac);

    struct esf_buf *frame = instance->frame;
    uint8_t saved = instance->cw_min;

    struct esf_txdesc *descriptor = frame->txdesc;
    uint32_t flags = descriptor->word0;

    if ((flags & 0x00000402u) != 0u ||
        (flags & 0x00480000u) == 0x00400000u) {
        int is_long = lmacIsLongFrame(frame);
        instance->cw_current = saved;
        if (is_long)
            instance->long_retry = 0;
        else
            instance->short_retry = 0;
        status = 127;
    } else {
        instance->cw_current = saved;
        instance->short_retry = 0;
        if ((flags & 0x00000100u) != 0u)
            instance->long_retry = 0;
    }

    descriptor->ack_snr = (uint8_t)status;
    instance->state = LMAC_AC_STATE_COMPLETE;
    descriptor->tx_status = 1;
    lmacEndFrameExchangeSequence(instance, 1, 0);
}
