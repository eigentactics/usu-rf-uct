/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern void stop_tx_tone(uint32_t);

uint32_t txcal_work_mode(void)
{
    stop_tx_tone(1);
    ((void (*)(uint32_t))g_phyFuns->set_txclk_en)(0);

    uint32_t a0 = ((uint32_t (*)(uint32_t))g_phyFuns->pbus_xpd_rx_on)(0);
    return ((uint32_t (*)(uint32_t))g_phyFuns->pbus_workmode)(a0);
}
