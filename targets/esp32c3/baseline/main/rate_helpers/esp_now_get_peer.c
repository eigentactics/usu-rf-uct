/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

int esp_now_get_peer(const uint8_t *peer_addr, struct esp_now_peer_info *peer)
{
    if (!espnow_lock_create())
        return ESP_ERR_ESPNOW_NO_MEM;

    espnow_lock();
    int result;
    if (ieee80211_espnow_get_init_flag()) {
        result = mt_get_peer(peer_addr, peer);
    } else {
        ESPNOW_LOGE("esp now not init!");
        result = ESP_ERR_ESPNOW_NOT_INIT;
    }
    espnow_unlock();
    return result;
}
