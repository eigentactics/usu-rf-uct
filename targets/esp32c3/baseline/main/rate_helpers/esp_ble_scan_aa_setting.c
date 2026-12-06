/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t ble_ll_scan_aa_setting(uint32_t a0, uint32_t a1);

uint32_t esp_ble_scan_aa_setting(uint32_t a0, uint32_t a1)
{
    return ble_ll_scan_aa_setting(a0, a1);
}
