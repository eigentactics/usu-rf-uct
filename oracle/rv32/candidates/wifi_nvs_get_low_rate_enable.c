/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *g_wifi_nvs;

uint8_t wifi_nvs_get_low_rate_enable(uint32_t index)
{
    return g_wifi_nvs[index == 0 ? 1185 : 1341];
}
