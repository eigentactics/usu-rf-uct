/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern uint32_t phy_i2c_init2(void);

typedef uint32_t (*phy_i2c_read_fn)(uint32_t, uint32_t, uint32_t);

__attribute__((section(".iram1")))
uint32_t phy_i2c_bbtop_wakeup(void)
{
    phy_i2c_read_fn read_reg = (phy_i2c_read_fn)g_phyFuns->i2c_read;
    uint32_t reg4 = read_reg(103u, 1u, 4u);

    /* Reload the dispatch slot after the first call. */
    read_reg = (phy_i2c_read_fn)g_phyFuns->i2c_read;
    uint32_t reg6 = read_reg(103u, 1u, 6u);

    if (reg4 == 16u && reg6 == 16u)
        return phy_i2c_init2();

    return reg6;
}
