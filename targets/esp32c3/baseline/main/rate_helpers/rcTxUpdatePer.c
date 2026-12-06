/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

extern void rcLowerSched(struct trc *, uint8_t);

void rcTxUpdatePer(struct trc *trc, uint8_t retries)
{
    uint8_t first_count = trc->cur_sched->tries[0].count;
    uint8_t attempts = (uint8_t)(retries <= first_count ? retries + 1
                                                        : first_count + 2);

    uint32_t packets = trc->per_packets;
    if (packets + UINT32_C(1) >= UINT32_C(0x02000000)) {
        uint32_t total = trc->per_attempts;
        trc->per_packets = packets >> 1;
        trc->per_attempts = total >> 1;
    }

    trc->per_packets++;
    trc->per_attempts += attempts;

    if (retries > 7) {
        trc->retry_penalty = (uint8_t)(trc->retry_penalty + 2);
    } else if (retries > 4) {
        trc->retry_penalty = (uint8_t)(trc->retry_penalty + 1);
    } else if (retries <= 2) {
        trc->retry_penalty = 0;
        return;
    }

    if (trc->retry_penalty > 6)
        rcLowerSched(trc, 1);
}
