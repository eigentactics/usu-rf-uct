/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"

extern uint32_t chan14_mic_cfg(uint32_t, uint32_t);

uint32_t chan14_mic_enable(uint32_t enable, uint32_t value)
{
    phy_param.chan14_mic_enable = (uint8_t)enable;

    if (enable == 0)
        return chan14_mic_cfg(enable, value);

    if ((int32_t)value > 48)
        value = 48;

    phy_param.chan14_mic_power = (uint8_t)value;
    return enable;
}
