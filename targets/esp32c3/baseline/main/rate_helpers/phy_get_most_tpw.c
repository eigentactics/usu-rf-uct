/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "phy/phy_param.h"
extern uint8_t chip7_phy_init_ctrl[42];

extern void rom1_get_chan_target_power(uint8_t channel, int8_t offset,
                                      uint8_t *powers, uint8_t *table,
                                      uint8_t mode, uint8_t *init_ctrl,
                                      uint8_t *extra);

uint32_t phy_get_most_tpw(void)
{
    _Alignas(16) uint8_t powers[24];
    uint8_t saved = PHY_PARAM_BYTES[516];
    int32_t maximum = -128;

    PHY_PARAM_BYTES[516] = 0;

    for (uint8_t channel = 1; channel <= 14; ++channel) {
        rom1_get_chan_target_power(channel, (int8_t)phy_param.most_tpw,
                                   powers, phy_param.wifi_init_power, PHY_PARAM_BYTES[260],
                                   chip7_phy_init_ctrl, PHY_PARAM_BYTES + 261);

        for (unsigned i = 0; i < 14; ++i) {
            int32_t power = (int8_t)powers[i];
            if (power > maximum)
                maximum = power;
        }
    }

    PHY_PARAM_BYTES[516] = saved;
    return (uint32_t)maximum;
}
