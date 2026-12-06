/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ble_ll_scan_channel_setting(uint8_t channel);

uint32_t esp_ble_scan_channel_setting(uint32_t setting)
{
    if (setting > 3u)
        return 1u;

    ble_ll_scan_channel_setting((uint8_t)(setting == 0u ? 0u : setting + 36u));
    return 0u;
}
