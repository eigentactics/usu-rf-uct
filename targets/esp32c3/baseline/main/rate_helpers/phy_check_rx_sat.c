/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"
#include "phy/regs.h"

extern void phy_force_rx_gain_trig(void);
extern void ets_delay_us(uint32_t);

uint32_t phy_check_rx_sat(void)
{
    _Alignas(uint32_t) uint8_t gain[8] = {0, 1, 0, 1, 0, 1, 0, 1};
    volatile uint32_t *const status =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x8cu);
    unsigned count = 0;

    ((void (*)(void))g_phyFuns->pbus_debugmode)();
    ((void (*)(uint32_t))g_phyFuns->pbus_xpd_rx_on)(0);
    ((void (*)(uint8_t *))g_phyFuns->pbus_set_dco)(gain);
    phy_force_rx_gain_trig();
    ets_delay_us(5);

    for (unsigned i = 0; i < 100; ++i) {
        uint32_t sample = *status;
        if (((sample >> 12) & 0x7fu) <= 69u)
            ++count;
    }

    if (count != 0)
        phy_param.rx_sat = 1;

    return ((uint32_t (*)(void))g_phyFuns->pbus_workmode)();
}
