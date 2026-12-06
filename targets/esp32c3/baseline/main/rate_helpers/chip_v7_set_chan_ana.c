/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"

extern uint32_t set_channel_rfpll_freq(uint32_t, uint32_t, uint32_t);

uint32_t chip_v7_set_chan_ana(uint32_t channel)
{
    uint32_t result = set_channel_rfpll_freq(channel, phy_param.init_data_param[1], 0u);
    phy_param.channel = (uint8_t)channel;
    return result;
}
