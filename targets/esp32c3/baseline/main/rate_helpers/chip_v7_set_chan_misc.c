/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"

extern void wr_rx_gain_mem(uint32_t, uint32_t, uint8_t *,
                           uint8_t *, uint8_t *, uint8_t *,
                           uint32_t, uint32_t);
extern void rom_set_chan_reg(uint32_t);
extern uint32_t ram1_wifi_set_tx_gain(uint32_t, uint32_t);

uint32_t chip_v7_set_chan_misc(uint32_t channel)
{
    _Alignas(4) uint8_t gain_table[8] = {
        0xa0, 0x84, 0x8e, 0xe6, 0xee, 0xd0, 0xd4, 0xf2
    };
    uint8_t gain_index = (uint8_t)(PHY_PARAM_BYTES[0x1f6] + 1u);

    wr_rx_gain_mem(0, 1, gain_table, (uint8_t *)phy_param.rxdc_rfrx_wifi,
                   (uint8_t *)phy_param.rxdc_rxbb_wifi, (uint8_t *)phy_param.rxdc_chan_wifi, gain_index, 0);
    rom_set_chan_reg(1);
    return ram1_wifi_set_tx_gain((uint8_t)channel, 0);
}
