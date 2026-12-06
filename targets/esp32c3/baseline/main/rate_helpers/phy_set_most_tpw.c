/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"

extern uint32_t ram1_wifi_set_tx_gain(uint32_t, uint32_t);

uint32_t phy_set_most_tpw(uint32_t tpw)
{
    phy_param.most_tpw = (uint8_t)tpw;
    return ram1_wifi_set_tx_gain(phy_param.channel, 0);
}
