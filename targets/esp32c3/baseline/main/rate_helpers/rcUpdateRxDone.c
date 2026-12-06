/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

extern uint32_t wDevCtrl;

static int signed_byte(uint8_t value)
{
    return value < 128 ? (int)value : (int)value - 256;
}

void rcUpdateRxDone(struct trc *trc, const int8_t *rx)
{
    if ((trc->rc_flags & TRC_RC_DEFAULT) != 0 ||
        (trc->ampdu_flags & TRC_HOLD_RX_SNR) != 0)
        return;

    /* The firmware symbol names the base of the control block. */
    const uint8_t *bias_addr =
        (const uint8_t *)((uintptr_t)&wDevCtrl + 0x2eu);
    uint8_t bias = *bias_addr;
    uint8_t sample_byte = (uint8_t)((uint8_t)rx[0] + bias);
    int sample = signed_byte(sample_byte);
    int previous = trc->rx_snr;
    int average = 0;
    int initial = sample;

    if (previous != 127) {
        int sum = previous + sample;
        /* Match an arithmetic right shift, including for negative odd sums. */
        average = (sum - (sum < 0)) / 2;
        initial = average;
    }

    trc->rx_snr = (int8_t)sample_byte;

    int smooth = trc->rx_snr_avg;
    trc->rx_snr_avg = (int8_t)(smooth == 127 ? initial : (3 * smooth + average) / 4);
}
