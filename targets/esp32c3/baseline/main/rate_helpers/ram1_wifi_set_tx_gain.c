/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "phy/phy_param.h"

extern uint8_t chip7_phy_init_ctrl[];

extern void rom1_get_chan_target_power(
    uint32_t channel, int32_t power_offset, uint8_t *target_power,
    uint8_t *power_table, uint32_t control, void *init_ctrl,
    uint8_t *channel_data);

extern void rom1_wifi_get_tx_gain(
    uint32_t channel, uint8_t *gain_params, uint8_t *target_power,
    int32_t gain_offset, int32_t power_delta, uint8_t *table_14,
    uint8_t *table_32, uint8_t *table_68, uint8_t *wifi_diggain,
    uint8_t *wifi_bbgain, uint8_t *wifi_pagain, uint8_t *params,
    uint32_t flags);

extern void rom_set_tx_gain_mem(
    uint32_t start, uint32_t count, uint8_t *wifi_pagain,
    uint8_t *wifi_bbgain, uint8_t *txdc, uint8_t *txiq);

extern uint32_t rom1_wifi_tx_dig_gain(uint8_t *wifi_diggain);

static int32_t signed_byte(uint8_t value)
{
    return (int32_t)value - ((value & 0x80u) ? 256 : 0);
}

uint32_t ram1_wifi_set_tx_gain(uint32_t channel, uint32_t flags)
{
    const int32_t correct_power = signed_byte(phy_param.wifi_correct_power);
    const int32_t backoff = signed_byte(phy_param.target_power_backoff);
    _Alignas(16) uint8_t scratch[32];
    uint8_t *const target_power = scratch;
    uint8_t *const power_table = scratch + 16;

    for (unsigned i = 0; i < 14; ++i)
        power_table[i] = phy_param.wifi_init_power[i];

    if (PHY_PARAM_BYTES[153] != 0)
        return channel;

    rom1_get_chan_target_power(
        channel, signed_byte(phy_param.most_tpw), target_power, power_table,
        PHY_PARAM_BYTES[260], chip7_phy_init_ctrl, PHY_PARAM_BYTES + 261);

    rom1_wifi_get_tx_gain(
        channel, phy_param.wifi_pwctrl_atten, target_power, signed_byte(phy_param.wifi_cal_power),
        signed_byte((uint8_t)(correct_power - backoff)),
        PHY_PARAM_BYTES + 14, PHY_PARAM_BYTES + 32, PHY_PARAM_BYTES + 68,
        phy_param.wifi_diggain, (uint8_t *)phy_param.wifi_bbgain, phy_param.wifi_pagain,
        PHY_PARAM_BYTES, flags);

    rom_set_tx_gain_mem(
        0, 14, phy_param.wifi_pagain, (uint8_t *)phy_param.wifi_bbgain,
        (uint8_t *)phy_param.txdc, (uint8_t *)phy_param.txiq);

    return rom1_wifi_tx_dig_gain(phy_param.wifi_diggain);
}
