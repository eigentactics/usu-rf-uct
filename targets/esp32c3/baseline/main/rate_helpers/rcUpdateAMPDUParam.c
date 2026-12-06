/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

void rcUpdateAMPDUParam(struct trc *trc, uint8_t mode, uint16_t exponent,
                        uint8_t density)
{
    uint16_t limit;
    uint16_t spacing;

    trc->phy_mode = mode;
    if (mode < TRC_PHY_HT20 || mode >= TRC_PHY_LR)
        return;

    /* 802.11 maximum A-MPDU length exponent: 2^(13 + exponent) - 1. */
    switch (exponent) {
    case 1:  limit = 16383; break;
    case 2:  limit = 32767; break;
    case 3:  limit = 65535; break;
    default: limit = 8191;  break;
    }
    trc->ampdu_max_len = limit;

    if (density < 5)
        spacing = 20;
    else if (density == 5)
        spacing = mode < TRC_PHY_HT40 ? 40 : 76;
    else if (density == 6)
        spacing = mode < TRC_PHY_HT40 ? 76 : 152;
    else
        spacing = mode < TRC_PHY_HT40 ? 148 : 300;

    trc->ampdu_spacing = spacing;
}
