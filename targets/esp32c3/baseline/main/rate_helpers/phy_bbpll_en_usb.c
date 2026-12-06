/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"

uint32_t phy_bbpll_en_usb(uint32_t enable)
{
    phy_param.bbpll_en_usb = (uint8_t)enable;
    return enable;
}
