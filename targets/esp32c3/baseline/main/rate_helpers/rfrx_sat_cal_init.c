/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"


extern void pbus_rx_dco_cal(uint32_t, uint8_t *, uint32_t, uint32_t,
                            uint32_t);
extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t);

typedef void (*phy_fn0)(void);
typedef void (*phy_fn1)(uint32_t);
typedef void (*phy_fn3)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_ret_fn3)(uint32_t, uint32_t, uint32_t);

uint32_t rfrx_sat_cal_init(uint32_t arg0, uint32_t arg1,
                          uint32_t arg2, uint32_t arg3)
{
    _Alignas(uint32_t) uint8_t dco_pattern[8] = {0, 1, 0, 1, 0, 1, 0, 1};

    ((phy_fn0)g_phyFuns->pbus_debugmode)();
    ((phy_fn0)g_phyFuns->pbus_xpd_rx_off)();
    ((phy_fn1)g_phyFuns->pbus_xpd_rx_on)(0);
    ((phy_fn1)g_phyFuns->loopback_mode_en)(1);
    ((phy_fn3)g_phyFuns->set_loopback_gain)(arg2, arg0, arg1);

    pbus_rx_dco_cal(4000, dco_pattern, 10, 0, 0);
    start_tx_tone_step(1, 128, arg3, 0, 0, 0);

    (void)((phy_ret_fn3)g_phyFuns->pbus_force_test)(1, 1, 497);
    return ((phy_ret_fn3)g_phyFuns->pbus_force_test)(1, 1, 505);
}
