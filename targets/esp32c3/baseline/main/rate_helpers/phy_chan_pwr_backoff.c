/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"

extern uint32_t ram1_wifi_set_tx_gain(uint32_t, uint32_t);

uint32_t phy_chan_pwr_backoff(uint32_t backoff)
{
    phy_param.chan_pwr_backoff = (uint8_t)backoff;
    return ram1_wifi_set_tx_gain(phy_param.channel, 0u);
}
