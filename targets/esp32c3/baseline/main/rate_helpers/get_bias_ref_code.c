/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"


typedef void (*phy_write_fn)(uint32_t, uint32_t, uint32_t,
                             uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_read_fn)(uint32_t);

uint32_t get_bias_ref_code(void)
{
    ((phy_write_fn)g_phyFuns->i2c_write_mask)(I2C_BIAS, I2C_BIAS_HOSTID, 2, 1, 1, 1);
    ((phy_write_fn)g_phyFuns->i2c_write_mask)(I2C_BIAS, I2C_BIAS_HOSTID, 7, 3, 2, 1);

    uint32_t code = ((phy_read_fn)g_phyFuns->get_sar2_vol)(3);

    ((phy_write_fn)g_phyFuns->i2c_write_mask)(I2C_BIAS, I2C_BIAS_HOSTID, 2, 1, 1, 0);
    ((phy_write_fn)g_phyFuns->i2c_write_mask)(I2C_BIAS, I2C_BIAS_HOSTID, 7, 3, 2, 0);

    return code;
}
