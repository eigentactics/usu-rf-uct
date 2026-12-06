/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

#include <string.h>

/*
 * Registered with net80211 as the vendor-action key lookup: returns the
 * peer's key slot (struct mt_key *) or 0. The second argument is unused.
 */
int mt_get_lmk(const uint8_t *peer_addr, uint8_t *unused)
{
    (void)unused;

    if (peer_addr == NULL) {
        ESPNOW_LOGE("Peer addr is null");
        return 0;
    }

    for (const struct mt_peer *peer = g_mt.head; peer != NULL; peer = peer->next) {
        if (memcmp(peer->peer_addr, peer_addr, ESP_NOW_ETH_ALEN) == 0)
            return (int)(uintptr_t)peer->key;
    }
    return 0;
}
