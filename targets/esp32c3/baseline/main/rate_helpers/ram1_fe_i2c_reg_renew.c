/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"
#include "phy/phy_param.h"

typedef uint32_t (*phy_i2c_write_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

__attribute__((section(".iram1")))
uint32_t ram1_fe_i2c_reg_renew(void)
{
    MMIO32((DR_REG_RTC_I2C_BASE + 0x58u)) = (MMIO32((DR_REG_RTC_I2C_BASE + 0x58u)) & 0xffffff00u) | 0x40u;
    MMIO32((DR_REG_RTC_I2C_BASE + 0x60u)) = (MMIO32((DR_REG_RTC_I2C_BASE + 0x60u)) & 0xffff00ffu) | 0x3800u;
    MMIO32(DR_REG_FE_BASE) = MMIO32(DR_REG_FE_BASE) | 0x04000000u;
    MMIO32(DR_REG_FE_BASE) = MMIO32(DR_REG_FE_BASE) | 0x08000000u;
    MMIO32(ANA_CONFIG2_REG) = (MMIO32(ANA_CONFIG2_REG) & 0xfffe000fu) | 0x1fe00u;

    /* g_phyFuns is reloaded after the first call. */
    (void)((phy_i2c_write_fn)g_phyFuns->i2c_write)(
        I2C_BBPLL, I2C_BBPLL_HOSTID, 4u, phy_param.bbpll_reg4);
    uint32_t result =
        ((phy_i2c_write_fn)g_phyFuns->i2c_write)(
            I2C_BBPLL, I2C_BBPLL_HOSTID, 5u, phy_param.bbpll_reg5);

    MMIO32((DR_REG_FE_BASE + 0xfcu)) = (MMIO32((DR_REG_FE_BASE + 0xfcu)) & 0x0000ffffu) | 0x1e1e0000u;
    MMIO32((DR_REG_FE_BASE + 0xfcu)) = (MMIO32((DR_REG_FE_BASE + 0xfcu)) & 0xffff00ffu) | 0xc800u;

    /* The final MMIO operations leave the second call's a0 unchanged. */
    return result;
}
