/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"


extern uint32_t force_txrx_off(uint32_t);
extern void txdc_cal_init(uint8_t *, uint32_t, uint32_t, uint32_t);
extern void ram1_wifi_set_tx_gain(uint32_t, uint32_t);
extern void rx_table_track(uint32_t);
extern int phy_printf(const char *, ...);

uint32_t rfcal_track(uint32_t arg)
{
    int32_t threshold = (phy_param.track_temp_debug_flag & 2u) ?
        phy_param.track_temp_delta : 20;
    int32_t delta = phy_param.temp_code - phy_param.cal_temp_code;
    int32_t result = ((int32_t (*)(int32_t))g_phyFuns->abs_temp)(delta);

    if (result < threshold)
        return (uint32_t)result;

    /* The first hook is entered with the comparison result still in a0. */
    ((void (*)(int32_t))g_phyFuns->disable_wifi_agc)(result);
    force_txrx_off(1);
    txdc_cal_init((uint8_t *)phy_param.txdc, 15, 32, 0);
    ram1_wifi_set_tx_gain(phy_param.channel, 0);
    rx_table_track(arg);

    if (arg != 0) {
        int32_t previous = phy_param.cal_temp_code;
        int32_t current = phy_param.temp_code;
        phy_printf("cal:temp=%d,%d\n", current, previous);
    }

    /* Copied as an unsigned halfword. */
    *(uint16_t *)&phy_param.cal_temp_code = *(const uint16_t *)&phy_param.temp_code;

    /* The final tail call inherits a0 from force_txrx_off. */
    uint32_t a0 = force_txrx_off(0);
    return ((uint32_t (*)(uint32_t))g_phyFuns->enable_wifi_agc)(a0);
}
