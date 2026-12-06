/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

extern int rssi_margin(uint8_t, uint8_t);

uint8_t TRC_AMPDU_PER_UP_THRESHOLD(const struct trc *trc)
{
    uint8_t rate = trc->ampdu_rate;

    if (rate == 19)
        return (uint8_t)(116u - (uint32_t)rssi_margin((uint8_t)trc->ack_snr_avg, rate));

    if ((rate >= 20 && rate <= 23) || rate == 31)
        return (uint8_t)(121u - (uint32_t)rssi_margin((uint8_t)trc->ack_snr_avg, rate));

    return 121;
}
