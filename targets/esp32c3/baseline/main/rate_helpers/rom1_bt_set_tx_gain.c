/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "phy/phy_param.h"

extern void rom1_bt_get_tx_gain_new(
    uint8_t *, int32_t, int32_t, uint8_t *, uint8_t *, uint8_t *,
    uint8_t *, uint8_t *, int32_t, int32_t, uint32_t);
extern void rom_set_tx_gain_mem(
    uint32_t, uint32_t, uint8_t *, uint8_t *, uint8_t *, uint8_t *);
extern uint32_t rom_bt_tx_dig_gain(uint8_t *);

static int32_t sign_extend_byte(uint8_t value)
{
    return (int32_t)(value ^ 0x80u) - 128;
}

uint32_t rom1_bt_set_tx_gain(uint32_t gain)
{
    int32_t delta = sign_extend_byte(
        (uint8_t)((int32_t)phy_param.bt_correct_power - (int32_t)phy_param.target_power_backoff));
    int32_t offset = sign_extend_byte(phy_param.bt_cal_power);

    rom1_bt_get_tx_gain_new(
        phy_param.bt_pwctrl_atten, offset, delta, PHY_PARAM_BYTES + 104,
        PHY_PARAM_BYTES + 32, PHY_PARAM_BYTES + 118, phy_param.bt_diggain,
        phy_param.bt_pagain, -96, 3, gain);

    rom_set_tx_gain_mem(
        1, 16, phy_param.bt_pagain, PHY_PARAM_BYTES + 382,
        (uint8_t *)phy_param.bt_txdc, (uint8_t *)&phy_param.bt_txiq);

    return rom_bt_tx_dig_gain(phy_param.bt_diggain);
}
