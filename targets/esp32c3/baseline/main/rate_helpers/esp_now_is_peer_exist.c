/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

/*
 * Retail returns 1 ("exists") when the API mutex cannot be created, and the
 * init flag itself (0) when ESP-NOW is not initialized.
 */
uint32_t esp_now_is_peer_exist(const uint8_t *peer_addr)
{
    if (!espnow_lock_create())
        return 1;

    espnow_lock();
    uint32_t result = ieee80211_espnow_get_init_flag();
    if (result != 0)
        result = mt_is_peer_exist(peer_addr);
    else
        ESPNOW_LOGE("esp now not init!");
    espnow_unlock();
    return result;
}
