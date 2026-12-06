/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"

extern uint32_t phy_get_tsens_value(void) __attribute__((weak));

uint32_t rom1_tsens_temp_read(void)
{
    uint32_t value = phy_get_tsens_value();
    phy_param.temp_code = (int16_t)value;
    return value;
}
