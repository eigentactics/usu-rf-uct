/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "phy/phy_param.h"

uint32_t phy_param_set(uint32_t value)
{
    PHY_PARAM_BYTES[798] = (uint8_t)(value != 0);
    return value;
}
