/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

extern uint8_t rcGetDefaultHigestRateIdx(struct trc *);
extern uint8_t rcGet11BHighestRateIdx(uint8_t);
extern uint8_t rcGet11GHighestRateIdx(uint8_t);
extern uint8_t rcGet11NHighestRateIdx(uint8_t);

uint8_t rcGetHighestRateIdx(struct trc *trc, uint8_t rate, uint8_t use_phy_mode)
{
    if (use_phy_mode == 0)
        return rcGetDefaultHigestRateIdx(trc);

    const unsigned char mode = trc->phy_mode;

    if (mode == TRC_PHY_11B)
        return rcGet11BHighestRateIdx(rate);
    if (mode == TRC_PHY_11G)
        return rcGet11GHighestRateIdx(rate);
    if (mode < TRC_PHY_LR)
        return rcGet11NHighestRateIdx(rate);

    return rcGetDefaultHigestRateIdx(trc);
}
