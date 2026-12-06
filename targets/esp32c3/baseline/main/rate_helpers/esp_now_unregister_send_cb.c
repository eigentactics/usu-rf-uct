/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

int esp_now_unregister_send_cb(void)
{
    if (!espnow_lock_create())
        return ESP_ERR_ESPNOW_NO_MEM;

    espnow_lock();
    int result;
    if (ieee80211_espnow_get_init_flag()) {
        mt_unregister_send_cb();
        result = ESP_OK;
    } else {
        ESPNOW_LOGE("esp now not init!");
        result = ESP_ERR_ESPNOW_NOT_INIT;
    }
    espnow_unlock();
    return result;
}
