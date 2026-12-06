/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"

void bias_dreg_i2c_set_part_0(void) __asm__("bias_dreg_i2c_set.part.0");

typedef uint32_t (*i2c_write_fn)(uint8_t, uint8_t, uint8_t, uint8_t);

/* Define the same assembler symbol with a return type that preserves a0. */
uint32_t bias_dreg_i2c_set_part_0_impl(void)
    __asm__("bias_dreg_i2c_set.part.0")
    __attribute__((section(".iram1")));

uint32_t bias_dreg_i2c_set_part_0_impl(void)
{
    i2c_write_fn write_reg = (i2c_write_fn)g_phyFuns->i2c_write;
    (void)write_reg(I2C_BIAS, I2C_BIAS_HOSTID, 0, 204);

    write_reg = (i2c_write_fn)g_phyFuns->i2c_write;
    return write_reg(I2C_BIAS, I2C_BIAS_HOSTID, 1, 124);
}
