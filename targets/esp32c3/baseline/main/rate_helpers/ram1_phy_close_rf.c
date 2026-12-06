/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern void bias_dreg_i2c_set(uint32_t);
extern uint32_t rom_phy_bbpll_cal(uint32_t);

__attribute__((section(".iram1")))
uint32_t ram1_phy_close_rf(void)
{
    ((void (*)(void))g_phyFuns->phy_xpd_rf)();
    bias_dreg_i2c_set(0);
    ((void (*)(uint32_t, uint32_t, uint32_t, uint32_t))g_phyFuns->i2c_write)(
        103, 1, 2, 6);

    /* The tail jump leaves a0 as set by rom_phy_bbpll_cal. */
    uint32_t a0 = rom_phy_bbpll_cal(1);
    return ((uint32_t (*)(uint32_t))g_phyFuns->phy_dis_hw_set_freq)(a0);
}
