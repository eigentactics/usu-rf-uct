/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"

extern void target_power_backoff(uint32_t);
extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
extern uint32_t chip_v7_set_chan(int32_t, int32_t);

uint32_t phy_txtone_stop(void)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)DR_REG_FE_BASE;

    target_power_backoff(0);
    start_tx_tone_step(0, 0, 0, 0, 0, 0);

    *reg = *reg & ~UINT32_C(2);

    ((void (*)(uint32_t))g_phyFuns->force_txon)(0);

    const int32_t arg1 = (int8_t)PHY_PARAM_BYTES[500];
    const int32_t arg0 = (int8_t)phy_param.channel;
    return chip_v7_set_chan(arg0, arg1);
}
