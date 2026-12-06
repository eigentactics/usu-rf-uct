/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

#include <string.h>

struct mt_peer *mt_get_peer_info(const uint8_t *peer_addr)
{
    if (peer_addr == NULL) {
        ESPNOW_LOGE("Peer address is NULL");
        return NULL;
    }

    for (struct mt_peer *peer = g_mt.head; peer != NULL; peer = peer->next) {
        if (memcmp(peer->peer_addr, peer_addr, ESP_NOW_ETH_ALEN) == 0)
            return peer;
    }
    return NULL;
}
