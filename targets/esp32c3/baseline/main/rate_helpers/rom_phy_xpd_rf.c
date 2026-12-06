/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"


__attribute__((section(".iram1")))
uint32_t rom_phy_xpd_rf(void)
{
    volatile uint32_t *const wifi_bb_cfg =
        (volatile uint32_t *)(uintptr_t)SYSCON_WIFI_BB_CFG_REG;
    volatile uint32_t *const ana_conf =
        (volatile uint32_t *)(uintptr_t)RTC_CNTL_ANA_CONF_REG;
    volatile uint32_t *const reg_600061c0 =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x1c0u);

    uint32_t saved = ((uint32_t (*)(void))g_phyFuns->enter_critical_phy)();
    ((void (*)(void))g_phyFuns->disable_agc)();

    *wifi_bb_cfg &= 0xfffffffdu;

    ((void (*)(void))g_phyFuns->pbus_debugmode)();
    ((void (*)(uint32_t, uint32_t, uint32_t))g_phyFuns->pbus_force_test)(1u, 1u, 0u);
    ((void (*)(void))g_phyFuns->pbus_workmode)();

    /* Leaves bit 29, which rom_open_i2c_xpd() also sets, alone. */
    *ana_conf &= ~(RTC_CNTL_PLL_I2C_PU | RTC_CNTL_CKGEN_I2C_PU |
                       RTC_CNTL_RFRX_PBUS_PU | RTC_CNTL_TXRF_I2C_PU);
    *reg_600061c0 = (*reg_600061c0 & 0xffff0000u) | 0x5555u;

    return ((uint32_t (*)(uint32_t))g_phyFuns->exit_critical_phy)(saved);
}
