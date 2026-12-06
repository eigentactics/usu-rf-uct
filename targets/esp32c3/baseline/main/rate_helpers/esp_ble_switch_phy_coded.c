/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t btdm_switch_phy_coded_impl(uint32_t a0);

uint32_t esp_ble_switch_phy_coded(uint32_t a0)
{
    return btdm_switch_phy_coded_impl(a0);
}
