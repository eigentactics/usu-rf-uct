/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

typedef uint32_t (*i2c_write_fn)(uint8_t, uint8_t, uint8_t, uint8_t);
typedef void (*i2c_write_mask_fn)(uint8_t, uint8_t, uint8_t,
                                  uint8_t, uint8_t, uint8_t);

static inline uint32_t i2c_write(uint8_t block, uint8_t reg, uint8_t value)
{
    return ((i2c_write_fn)g_phyFuns->i2c_write)(block, 1, reg, value);
}

uint32_t phy_i2c_init2(void)
{
    unsigned reg29 = (unsigned)phy_param.rc_bt[2] + 10u;
    unsigned reg31 = (unsigned)phy_param.rc_bt[3] + 3u;
    const uint8_t reg22_23 = (uint8_t)(phy_param.rc_bt[1] + 4u);

    if (reg29 > 60u)
        reg29 = 60u;
    if (reg31 > 60u)
        reg31 = 60u;

    i2c_write(103, 36, 72);
    i2c_write(103, 40, 72);
    i2c_write(103, 37, 8);
    i2c_write(103, 41, 8);
    i2c_write(103, 44, 136);
    i2c_write(103, 48, 136);
    i2c_write(103, 45, 136);
    i2c_write(103, 49, 136);
    i2c_write(103, 52, 17);
    i2c_write(103, 53, 17);
    i2c_write(103, 54, 0);
    i2c_write(103, 55, 85);

    i2c_write(103, 4, phy_param.rc_wifi[0]);
    i2c_write(103, 5, phy_param.rc_wifi[0]);
    i2c_write(103, 12, phy_param.rc_wifi[1]);
    i2c_write(103, 13, phy_param.rc_wifi[1]);
    i2c_write(103, 6, phy_param.rc_wifi[2]);
    i2c_write(103, 7, phy_param.rc_wifi[2]);
    i2c_write(103, 14, phy_param.rc_wifi[3]);
    i2c_write(103, 15, phy_param.rc_wifi[3]);
    i2c_write(103, 20, phy_param.rc_bt[0]);
    i2c_write(103, 21, phy_param.rc_bt[0]);
    i2c_write(103, 28, phy_param.rc_bt[2]);
    i2c_write(103, 29, (uint8_t)reg29);
    i2c_write(103, 22, reg22_23);
    i2c_write(103, 23, reg22_23);
    i2c_write(103, 30, phy_param.rc_bt[3]);
    i2c_write(103, 31, (uint8_t)reg31);
    i2c_write(103, 56, 255);

    ((i2c_write_mask_fn)g_phyFuns->i2c_write_mask)(103, 1, 2, 3, 2, 1);

    i2c_write(98, 0, 168);
    i2c_write(98, 11, 104);
    return i2c_write(98, 2, 136);
}
