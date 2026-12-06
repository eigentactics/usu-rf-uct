/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

extern void bias_dreg_i2c_set(uint32_t);
extern void bias_dreg_i2c_set_part_0(uint32_t)
    __asm__("bias_dreg_i2c_set.part.0");

/* Read the RV32 a0 result that the original tail call passes through. */
extern uint32_t bias_dreg_i2c_set_part_0_result(uint32_t)
    __asm__("bias_dreg_i2c_set.part.0");

typedef uint32_t (*i2c_read_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*i2c_write_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*i2c_write_field_fn)(uint32_t, uint32_t, uint32_t,
                                      uint32_t, uint32_t, uint32_t);

uint32_t bias_reg_set(uint32_t mode)
{
    if ((mode & 1u) == 0)
        return bias_dreg_i2c_set_part_0_result(0);

    bias_dreg_i2c_set(0);

    if (phy_param.ulp_code_init == 0) {
        i2c_read_fn read_reg = (i2c_read_fn)g_phyFuns->i2c_read;
        uint32_t low = (read_reg(PHY_I2C_REG(I2C_ULP, I2C_ULP_OCODE)) - 15u) & 0xffffu;
        int32_t adjusted = (int32_t)low;
        if (low & 0x8000u)
            adjusted -= 0x10000;
        phy_param.ulp_code_init = (uint8_t)(adjusted < 60 ? 60 : adjusted);
    }

    i2c_write_fn write_reg = (i2c_write_fn)g_phyFuns->i2c_write;
    uint32_t bias = phy_param.ulp_code_init;
    phy_param.ulp_code_set = (uint8_t)bias;
    write_reg(PHY_I2C_REG(I2C_ULP, I2C_ULP_EXT_CODE), bias);

    i2c_write_field_fn write_field = (i2c_write_field_fn)g_phyFuns->i2c_write_mask;
    return write_field(PHY_I2C_FIELD(I2C_ULP, I2C_ULP_IR_FORCE_CODE), 1);
}
