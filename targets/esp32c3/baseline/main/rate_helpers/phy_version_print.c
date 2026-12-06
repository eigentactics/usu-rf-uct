/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern uint32_t phy_get_rf_cal_version(void);

uint32_t phy_version_print(void)
{
    uint32_t version = phy_get_rf_cal_version();

    return (uint32_t)phy_printf("phy_version: %d, %s, %s, %s\n", version,
                                "8bd8c6fc", "Apr 13 2026", "18:46:20");
}
