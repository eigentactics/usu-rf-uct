/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

uint8_t rcGetDefaultHigestRateIdx(const struct trc *trc)
{
    return trc->phy_mode == TRC_PHY_HT20 || trc->phy_mode == TRC_PHY_HT40;
}
