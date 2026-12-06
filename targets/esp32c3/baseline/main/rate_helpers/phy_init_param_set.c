/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"

uint32_t phy_init_param_set(uint32_t value)
{
    value &= 1u;
    phy_param.combo_module = (uint8_t)value;
    return value;
}
