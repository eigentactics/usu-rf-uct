/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern uint8_t phy_tx_pwr_track_en;
extern uint8_t phy_tx_pwr_correct_en;

extern uint32_t RFChannelSel(int8_t, int8_t);
extern void ets_delay_us(uint32_t);
extern uint32_t ram2_rfpll_cap_correct(uint8_t, uint32_t);
extern void tx_pwctrl_background(uint8_t, uint32_t);
extern uint32_t bt_track_pll_cap(void);

uint32_t rftest_set_chan(uint32_t channel, uint32_t option)
{
    uint32_t result = RFChannelSel((int8_t)channel, (int8_t)option);

    if (phy_param[156] != 0) {
        ets_delay_us(20);
        result = ram2_rfpll_cap_correct(phy_param[155], 0);
    }

    if (phy_tx_pwr_track_en != 0) {
        tx_pwctrl_background(phy_tx_pwr_correct_en, 0);
        return bt_track_pll_cap();
    }

    return result;
}
