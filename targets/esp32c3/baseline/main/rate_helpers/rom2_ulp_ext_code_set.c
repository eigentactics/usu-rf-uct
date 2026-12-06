/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

typedef uint32_t (*phy_read_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_write_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_field_fn)(uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t, uint32_t);

uint32_t rom2_ulp_ext_code_set(uint32_t);

/* The zero path forwards the incoming RV32 a1 even though the public
 * prototype names only a0. Bind both registers at the ABI entry point. */
uint32_t rom2_ulp_ext_code_set_abi(uint32_t enable, uint32_t incoming_a1)
    __asm__("rom2_ulp_ext_code_set");

uint32_t rom2_ulp_ext_code_set_abi(uint32_t enable, uint32_t incoming_a1)
{
    struct phy_funcs *funs = g_phyFuns;

    if (enable == 0)
        return ((phy_write_fn)funs->i2c_write)(
            PHY_I2C_REG(I2C_ULP, I2C_ULP_EXT_CODE), incoming_a1);

    uint32_t code = ((phy_read_fn)funs->i2c_read)(PHY_I2C_REG(I2C_ULP, I2C_ULP_OCODE));
    volatile struct phy_param *param = &phy_param;
    param->ulp_code_init = (uint8_t)code;
    param->ulp_code_set = (uint8_t)code;

    (void)((phy_write_fn)g_phyFuns->i2c_write)(PHY_I2C_REG(I2C_ULP, I2C_ULP_EXT_CODE), code);
    return ((phy_field_fn)g_phyFuns->i2c_write_mask)(
        PHY_I2C_FIELD(I2C_ULP, I2C_ULP_IR_FORCE_CODE), 1);
}
