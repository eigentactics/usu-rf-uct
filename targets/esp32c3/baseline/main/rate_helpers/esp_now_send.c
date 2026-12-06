/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

/*
 * A NULL peer_addr sends to every unicast peer: esp_now_fetch_peer-style
 * iteration over the list, stopping at the first failed send.
 */
int esp_now_send(const uint8_t *peer_addr, const uint8_t *data, uint32_t len)
{
    int result;

    if (!espnow_lock_create())
        return ESP_ERR_ESPNOW_NO_MEM;

    espnow_lock();
    uint32_t from_head = ieee80211_espnow_get_init_flag();

    if (from_head == 0) {
        ESPNOW_LOGE("esp now not init!");
        result = ESP_ERR_ESPNOW_NOT_INIT;
    } else if (peer_addr != NULL) {
        result = mt_send(peer_addr, data, len);
    } else {
        struct esp_now_peer_info *peer =
            g_osi_funcs_p->_wifi_malloc(sizeof *peer);

        if (peer == NULL) {
            ESPNOW_LOGE("Malloc peer fail");
            result = ESP_ERR_ESPNOW_NO_MEM;
        } else {
            result = ESP_ERR_ESPNOW_NOT_FOUND;
            while (mt_fetch_peer(from_head, peer) == ESP_OK) {
                if (mt_send(peer->peer_addr, data, len) != ESP_OK) {
                    result = ESP_ERR_ESPNOW_INTERNAL;
                    break;
                }
                result = ESP_OK;
                from_head = 0;
            }
            g_osi_funcs_p->_free(peer);
        }
    }

    espnow_unlock();
    return result;
}
