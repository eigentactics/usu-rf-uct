/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern void phy_i2c_enter_critical(void) __attribute__((weak));
extern void phy_i2c_exit_critical(void) __attribute__((weak));

typedef uint32_t (*phy_entry_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_unary_fn)(uint32_t);

__attribute__((section(".iram1")))
uint32_t rom1_chip_i2c_writeReg(uint32_t block, uint32_t host,
                               uint32_t reg, uint32_t value)
{
    uint32_t saved = ((phy_entry_fn)PHY_FUN(g_phyFuns, enter_critical_phy))(block, host, reg, value);

    phy_i2c_enter_critical();

    uint32_t index = ((phy_unary_fn)PHY_FUN(g_phyFuns, get_i2c_hostid))(block);
    uint32_t address = (index + UINT32_C(0x18003800)) << 2;
    volatile uint32_t *mmio = (volatile uint32_t *)(uintptr_t)address;

    *mmio = UINT32_C(0x05000000) | (value << 16) | (reg << 8) | block;
    while ((*mmio & UINT32_C(0x02000000)) != 0) {
    }

    phy_i2c_exit_critical();

    return ((phy_unary_fn)PHY_FUN(g_phyFuns, exit_critical_phy))(saved);
}
