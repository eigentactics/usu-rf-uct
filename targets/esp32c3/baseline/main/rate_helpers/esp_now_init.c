/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

extern int wifi_sta_restore_default_mac_wrapper(void *arg);

int esp_now_init(void)
{
    int result;

    if (!espnow_lock_create())
        return ESP_ERR_ESPNOW_NO_MEM;

    espnow_lock();

    if (ieee80211_espnow_get_init_flag()) {
        ESPNOW_LOGI("esp now already init!");
        result = ESP_OK;
        goto unlock;
    }

    if (g_wifi_menuconfig.privacy_enhancements != 0) {
        ESPNOW_LOGW("Privacy enhancements enabled, "
                    "restoring hardware MAC for ESP-NOW compatibility");

        struct wifi_ipc_config request = {
            wifi_sta_restore_default_mac_wrapper, NULL, 0
        };
        result = esp_wifi_ipc_internal(&request, true);
        if (result != ESP_OK) {
            ESPNOW_LOGE("Failed to restore hardware MAC (error %d), "
                        "cannot init ESP-NOW with random MAC", result);
            goto unlock;
        }
    }

    result = mt_init();
    if (result == ESP_OK)
        ieee80211_espnow_set_init_flag(true);

unlock:
    espnow_unlock();
    return result;
}
