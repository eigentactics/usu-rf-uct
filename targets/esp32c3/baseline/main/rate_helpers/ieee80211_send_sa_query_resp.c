/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/action.h"
#include "net80211/node.h"

extern int ieee80211_send_sa_query(struct net80211_node *, uint8_t, uint16_t);

int ieee80211_send_sa_query_resp(struct net80211_node *node, int arg1,
                                int arg2, void *arg3)
{
    (void)arg1;
    (void)arg2;

    if (node->pmf_enabled == 0 ||
        (((const uint8_t *)node)[offsetof(struct net80211_node, flags)] &
         NET80211_NODE_F_CONNECTED) == 0)
        return -1;

    const uint8_t *id = (const uint8_t *)arg3;
    uint16_t transaction_id = (uint16_t)(id[0] | ((uint16_t)id[1] << 8));

    return ieee80211_send_sa_query(
        node, IEEE80211_ACTION_SA_QUERY_RESPONSE, transaction_id);
}
