/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

/* Keep the external memcmp call. */
extern int mt_compare_bytes(const void *, const void *, size_t) __asm__("memcmp");

uint32_t mt_is_peer_exist(const uint8_t *peer_addr)
{
    if (peer_addr == NULL) {
        ESPNOW_LOGE("Peer address or peer is NULL");
        return 0;
    }

    for (struct mt_peer *peer = g_mt.head; peer != NULL; peer = peer->next) {
        if (mt_compare_bytes(peer->peer_addr, peer_addr, ESP_NOW_ETH_ALEN) == 0)
            return 1;
    }
    return 0;
}
