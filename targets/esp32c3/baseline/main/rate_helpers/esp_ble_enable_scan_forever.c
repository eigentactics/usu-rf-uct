/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t btdm_enable_scan_forever_impl(uint32_t a0);

uint32_t esp_ble_enable_scan_forever(uint32_t a0)
{
    return btdm_enable_scan_forever_impl(a0);
}
