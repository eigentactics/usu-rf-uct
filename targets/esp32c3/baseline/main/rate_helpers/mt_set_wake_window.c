/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

extern void esp_wifi_internal_configure_wake_window(bool enable, uint16_t *window);

int mt_set_wake_window(uint32_t window)
{
    if (g_mt.wake_window == window)
        return ESP_OK;

    esp_wifi_internal_configure_wake_window(false, &g_mt.wake_window);
    g_mt.wake_window = (uint16_t)window;

    if (window != 0)
        esp_wifi_internal_configure_wake_window(true, &g_mt.wake_window);

    return ESP_OK;
}
