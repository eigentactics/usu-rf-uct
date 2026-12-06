/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/node.h"

extern uint8_t *cnx_node_search(const uint8_t *);

uint8_t ieee80211_get_ptk(const uint8_t *addr)
{
    const uint8_t *node = cnx_node_search(addr);
    return node ? node[offsetof(struct net80211_node, key_index)] : 0;
}
