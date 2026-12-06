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

int cnx_is_any_node_connecting(void)
{
    struct net80211_vap *ap = net80211_ap_vap();
    if (ap == NULL)
        return 0;

    unsigned count = g_wifi_nvs->ap_max_conn;
    for (unsigned i = 0; i < count; ++i) {
        const struct net80211_node *node = *net80211_ap_node_slot(ap, i + 1);
        if (node != NULL && (node->flags & NET80211_NODE_F_CONNECTED) == 0)
            return 1;
    }

    return 0;
}
