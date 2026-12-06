/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"
extern void txdc_cal_v70(uint32_t);

typedef uint32_t (*read_reg_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*write_reg_fn)(uint32_t, uint32_t, uint32_t, uint32_t,
                             uint32_t, uint32_t);
typedef void (*noarg_fn)(void);
typedef void (*onearg_fn)(uint32_t);
typedef void (*twoarg_fn)(uint32_t, uint32_t);
typedef uint32_t (*read_field_fn)(uint32_t, uint32_t);
typedef void (*write_field_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*lookup_fn)(uint32_t);
typedef uint32_t (*restore_reg_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t txdc_cal_init(uint32_t base, uint32_t mode, uint32_t config,
                     uint32_t enable)
{
    if ((uint8_t)(phy_param.cal_mode - 16) <= 1)
        mode = 3;

    uint32_t saved = ((read_reg_fn)g_phyFuns->i2c_read)(I2C_BIAS, I2C_BIAS_HOSTID, 0);
    ((write_reg_fn)g_phyFuns->i2c_write_mask)(I2C_BIAS, I2C_BIAS_HOSTID, 0, 3, 0, 12);
    ((noarg_fn)g_phyFuns->pbus_debugmode)();
    ((twoarg_fn)g_phyFuns->pbus_xpd_tx_on)(mode, config);

    if (enable != 0) {
        struct phy_funcs *table = g_phyFuns;
        write_field_fn write_field = (write_field_fn)table->pbus_force_test;
        uint32_t value = ((read_field_fn)table->pbus_rd)(1, 1);
        write_field(1, 1, (uint16_t)(value | 2u));
    }

    for (uint32_t i = 0; i < 5; ++i) {
        uint32_t value = ((lookup_fn)g_phyFuns->index_to_txbbgain)(i);
        ((write_field_fn)g_phyFuns->pbus_force_test)(1, 2, value);
        txdc_cal_v70(base + 8u * i);
    }

    ((onearg_fn)g_phyFuns->pbus_xpd_rx_on)(0);
    ((noarg_fn)g_phyFuns->pbus_workmode)();
    return ((restore_reg_fn)g_phyFuns->i2c_write)(I2C_BIAS, I2C_BIAS_HOSTID, 0, saved);
}
