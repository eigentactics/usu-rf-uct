/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"

typedef uint32_t (*i2c_read_fn)(uint8_t, uint8_t, uint8_t);
typedef void (*i2c_write_mask_fn)(uint8_t, uint8_t, uint8_t,
                                  uint8_t, uint8_t, uint8_t);

static inline struct phy_funcs *load_phy_table(void)
{
    return *(struct phy_funcs *volatile *)&g_phyFuns;
}

uint32_t i2c_bbpll_set(void)
{
    volatile struct phy_param *param = &phy_param;
    struct phy_funcs *table;
    uint32_t result;
    uint8_t skip_write;

    ((i2c_write_mask_fn)load_phy_table()->i2c_write_mask)(
        PHY_I2C_FIELD(I2C_BBPLL, I2C_BBPLL_BBADC_DELAY2), 3);
    ((i2c_write_mask_fn)load_phy_table()->i2c_write_mask)(
        PHY_I2C_FIELD(I2C_BBPLL, I2C_BBPLL_BBADC_DVDD), 2);
    ((i2c_write_mask_fn)load_phy_table()->i2c_write_mask)(
        PHY_I2C_FIELD(I2C_BBPLL, I2C_BBPLL_BBADC_DCUR), 1);
    ((i2c_write_mask_fn)load_phy_table()->i2c_write_mask)(
        PHY_I2C_FIELD(I2C_BBPLL, I2C_BBPLL_DIV_ADC), 3);

    result = ((i2c_read_fn)load_phy_table()->i2c_read)(I2C_BBPLL, I2C_BBPLL_HOSTID, 9);
    table = load_phy_table();
    param->bbpll_reg9 = (uint8_t)result;

    result = ((i2c_read_fn)table->i2c_read)(I2C_BBPLL, I2C_BBPLL_HOSTID, 10);
    table = load_phy_table();
    param->bbpll_reg10 = (uint8_t)result;

    result = ((i2c_read_fn)table->i2c_read)(I2C_BBPLL, I2C_BBPLL_HOSTID, 4);
    skip_write = param->bbpll_en_usb;
    param->bbpll_reg4 = (uint8_t)result;

    if (skip_write == 0)
        ((i2c_write_mask_fn)load_phy_table()->i2c_write_mask)(
            PHY_I2C_FIELD(I2C_BBPLL, I2C_BBPLL_EN_USB), 0);

    result = ((i2c_read_fn)load_phy_table()->i2c_read)(I2C_BBPLL, I2C_BBPLL_HOSTID, 5);
    param->bbpll_reg5 = (uint8_t)result;
    return result;
}
