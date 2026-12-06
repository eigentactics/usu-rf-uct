/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t esp_wifi_internal_get_mac_clock_time(void)
{
    return *(volatile uint32_t *)(uintptr_t)0x60035000u;
}
