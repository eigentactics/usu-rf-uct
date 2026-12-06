/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern void phy_i2c_enter_critical(void) __attribute__((weak));
extern void phy_i2c_exit_critical(void) __attribute__((weak));

typedef uint32_t (*phy_call1_t)(uint32_t);
typedef uint32_t (*phy_call3_t)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_call4_t)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*phy_restore_t)(uint32_t);

__attribute__((section(".iram1")))
uint32_t rom1_chip_i2c_readReg(uint32_t block, uint32_t host, uint32_t reg)
{
    uint32_t saved = ((phy_call3_t)g_phyFuns->enter_critical_phy)(block, host, reg);

    phy_i2c_enter_critical();

    uint32_t arg1 = ((phy_call1_t)g_phyFuns->get_i2c_read_mask)(block);
    uint32_t arg2 = ((phy_call1_t)g_phyFuns->get_i2c_hostid)(block);
    uint32_t result = ((phy_call4_t)g_phyFuns->chip_i2c_readReg_org)(block, arg1, arg2, reg);

    phy_i2c_exit_critical();

    ((phy_restore_t)g_phyFuns->exit_critical_phy)(saved);
    return result;
}
