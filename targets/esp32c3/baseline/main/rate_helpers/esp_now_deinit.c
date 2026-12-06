/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

int esp_now_deinit(void)
{
    if (!espnow_lock_create())
        return ESP_ERR_ESPNOW_NO_MEM;

    espnow_lock();

    int result = ESP_OK;
    if (!ieee80211_espnow_get_init_flag()) {
        ESPNOW_LOGI("esp now already deinit!");
    } else {
        result = mt_deinit();
        if (result == ESP_OK)
            ieee80211_espnow_set_init_flag(false);
    }

    espnow_unlock();
    return result;
}
