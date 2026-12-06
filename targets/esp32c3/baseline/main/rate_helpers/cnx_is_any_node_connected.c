/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

int cnx_is_any_node_connected(void)
{
    struct net80211_vap *ap = net80211_ap_vap();
    if (ap == NULL)
        return 0;

    /*
     * The retail loop walks slots linearly from nodes[1] and never switches
     * to nodes_ext[]: with ap_max_conn > 10 it reads past nodes[10] into
     * node_bitmap and the words after it. Preserve that address sequence.
     */
    unsigned int count = g_wifi_nvs->ap_max_conn;
    uintptr_t slot = (uintptr_t)&ap->nodes[1];
    for (unsigned int i = 0; i < count; ++i) {
        struct net80211_node *node;
        memcpy(&node, (const void *)(slot + 4u * i), sizeof node);
        if (node != NULL)
            return 1;
    }

    return 0;
}
