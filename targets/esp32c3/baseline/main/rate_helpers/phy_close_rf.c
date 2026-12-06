/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"
extern void rom1_tsens_temp_read(void);
extern uint32_t ram1_phy_close_rf(void);

__attribute__((section(".iram1")))
uint32_t phy_close_rf(void)
{
    if (PHY_PARAM_BYTES[795] == 0)
        rom1_tsens_temp_read();

    PHY_PARAM_BYTES[796] = 1;
    return ram1_phy_close_rf();
}
