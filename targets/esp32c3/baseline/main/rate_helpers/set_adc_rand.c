/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"

extern uint32_t pbus_rx_dco_cal(uint32_t, uint8_t *, uint32_t,
                               uint32_t, uint32_t);

typedef uint32_t (*phy_reg_call)(uint32_t);
typedef void (*phy_buffer_call)(uint8_t *);
typedef void (*phy_three_arg_call)(uint32_t, uint32_t, uint32_t);

uint32_t set_adc_rand(uint32_t enable)
{
    uint32_t a0;

    if (enable == 0) {
        a0 = ((phy_reg_call)g_phyFuns->pbus_xpd_rx_off)(0);
        ((phy_reg_call)g_phyFuns->pbus_workmode)(a0);
        ((phy_reg_call)g_phyFuns->set_rxclk_en)(0);
        return ((phy_reg_call)g_phyFuns->set_txclk_en)(0);
    }

    _Alignas(4) uint8_t cal[16] = {
        0, 1, 0, 1, 0, 1, 0, 1,
        0, 1, 0, 1, 0, 1, 0, 1
    };
    volatile uint32_t *const ana_conf =
        (volatile uint32_t *)(uintptr_t)RTC_CNTL_ANA_CONF_REG;
    volatile uint32_t *const reg_6110 =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x110u);

    ((phy_reg_call)g_phyFuns->set_rxclk_en)(1);
    a0 = ((phy_reg_call)g_phyFuns->set_txclk_en)(1);

    /* Bit 29 has no soc/ name. */
    *ana_conf |= RTC_CNTL_PLL_I2C_PU | RTC_CNTL_CKGEN_I2C_PU | BIT(29) |
                 RTC_CNTL_RFRX_PBUS_PU | RTC_CNTL_TXRF_I2C_PU;
    *reg_6110 |= UINT32_C(0x01000000);

    ((phy_reg_call)g_phyFuns->pbus_debugmode)(a0);
    ((phy_buffer_call)g_phyFuns->pbus_set_dco)(cal + 8);
    ((phy_reg_call)g_phyFuns->pbus_xpd_rx_on)(0);
    ((phy_three_arg_call)g_phyFuns->pbus_force_test)(0, 1, 0);

    return pbus_rx_dco_cal(4000, cal, 10, 0, 0);
}
