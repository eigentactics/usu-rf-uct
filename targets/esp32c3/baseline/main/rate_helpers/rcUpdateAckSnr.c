/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

void rcUpdateAckSnr(struct trc *trc, int8_t ack_snr)
{
    if (ack_snr == 127)
        return;

    int previous = trc->ack_snr;
    int average = 0;

    if (previous != 127) {
        int sum = previous + ack_snr;
        /* Match arithmetic right shift, which rounds toward negative infinity. */
        average = (sum - (sum < 0)) / 2;
    }

    int filtered = trc->ack_snr_avg;
    trc->ack_snr = ack_snr;

    /* Unlike the shift above, signed division rounds toward zero. */
    trc->ack_snr_avg = (int8_t)(filtered == 127
                                ? average
                                : (3 * filtered + average) / 4);
}
