/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

typedef uint32_t (*restart_cal_op)(uint32_t, uint32_t, uint32_t,
                                   uint32_t, uint32_t, uint32_t);

uint32_t restart_cal(void)
{
    ((restart_cal_op)g_phyFuns->i2c_write_mask)(98, 1, 0, 6, 6, 1);
    ((restart_cal_op)g_phyFuns->i2c_write_mask)(98, 1, 0, 5, 5, 0);
    ((restart_cal_op)g_phyFuns->i2c_write_mask)(98, 1, 0, 5, 5, 1);
    return ((restart_cal_op)g_phyFuns->i2c_write_mask)(98, 1, 0, 6, 6, 0);
}
