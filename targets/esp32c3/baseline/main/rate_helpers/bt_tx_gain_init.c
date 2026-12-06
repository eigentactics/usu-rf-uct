/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"

extern void bt_txdc_cal(void);
extern void bt_txiq_cal(void);
extern void bt_tx_pwctrl_init(void);
extern void rom1_bt_set_tx_gain(uint32_t gain);
extern uint32_t bt_txpwr_freq(uint8_t *param);

uint32_t bt_tx_gain_init(void)
{
    bt_txdc_cal();
    bt_txiq_cal();
    bt_tx_pwctrl_init();
    rom1_bt_set_tx_gain(0);
    return bt_txpwr_freq(phy_param.bt_pwctrl_atten);
}
