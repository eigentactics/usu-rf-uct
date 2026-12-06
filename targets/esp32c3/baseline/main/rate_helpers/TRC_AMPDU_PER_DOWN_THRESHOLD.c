/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

extern int rssi_margin(uint8_t, uint8_t);

uint8_t TRC_AMPDU_PER_DOWN_THRESHOLD(const struct trc *trc)
{
    const uint8_t rate = trc->ampdu_rate;
    uint32_t base;

    switch (rate) {
    case 19:
        base = 108;
        break;
    case 20:
        base = 109;
        break;
    case 21:
    case 23:
        base = 115;
        break;
    case 22:
    case 31:
        base = 114;
        break;
    default:
        return 114;
    }

    return (uint8_t)(base - (uint32_t)rssi_margin((uint8_t)trc->ack_snr_avg, rate));
}
