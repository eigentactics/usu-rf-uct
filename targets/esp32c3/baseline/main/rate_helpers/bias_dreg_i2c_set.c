/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"

extern void bias_dreg_i2c_set_part_0(uint32_t)
    __asm__("bias_dreg_i2c_set.part.0");

/* The original tail call forwards a0, so capture it as the return value. */
extern uint32_t bias_dreg_i2c_set_part_0_result(uint32_t)
    __asm__("bias_dreg_i2c_set.part.0");

typedef uint32_t (*phy_i2c_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t bias_dreg_i2c_set(uint32_t value)
{
    if (value != 0)
        return bias_dreg_i2c_set_part_0_result(value);

    ((phy_i2c_fn)g_phyFuns->i2c_write)(I2C_BIAS, I2C_BIAS_HOSTID, 0, 119);
    return ((phy_i2c_fn)g_phyFuns->i2c_write)(I2C_BIAS, I2C_BIAS_HOSTID, 1, 119);
}
