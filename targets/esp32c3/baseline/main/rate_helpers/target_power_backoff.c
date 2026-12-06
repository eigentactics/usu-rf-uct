/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "phy/phy_param.h"
extern void ram1_wifi_set_tx_gain(uint32_t, uint32_t);
extern uint32_t rom1_bt_set_tx_gain(uint32_t);

uint32_t target_power_backoff(uint32_t value)
{
    phy_param.target_power_backoff = (uint8_t)value;
    ram1_wifi_set_tx_gain(phy_param.channel, 0);
    return rom1_bt_set_tx_gain(0);
}
