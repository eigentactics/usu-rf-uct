/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/node.h"

extern uint8_t *cnx_node_search(const uint8_t *);

int esp_wifi_ap_is_sta_sae_reauth_node(const uint8_t *addr)
{
    if (!addr)
        return 0;

    const uint8_t *node = cnx_node_search(addr);
    if (!node)
        return 0;

    return node[offsetof(struct net80211_node, flags) + 3] &
           (NET80211_NODE_F_SAE_AUTH_DONE >> 24);
}
