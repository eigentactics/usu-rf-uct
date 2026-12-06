/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

#include <string.h>

extern void mt_copy_peer(struct esp_now_peer_info *out, const struct mt_peer *peer);

int mt_get_peer(const uint8_t *peer_addr, struct esp_now_peer_info *out)
{
    if (peer_addr == NULL || out == NULL) {
        ESPNOW_LOGE("Peer address or peer is NULL");
        return ESP_ERR_ESPNOW_ARG;
    }

    for (struct mt_peer *peer = g_mt.head; peer != NULL; peer = peer->next) {
        if (memcmp(peer->peer_addr, peer_addr, ESP_NOW_ETH_ALEN) == 0) {
            mt_copy_peer(out, peer);
            return ESP_OK;
        }
    }

    return ESP_ERR_ESPNOW_NOT_FOUND;
}
