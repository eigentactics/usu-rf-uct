/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t ble_txpwr_lvl_range_get(uint32_t a0, uint32_t a1);

uint32_t esp_ble_txpower_lvl_range_get(uint32_t a0, uint32_t a1)
{
    return ble_txpwr_lvl_range_get(a0, a1);
}
