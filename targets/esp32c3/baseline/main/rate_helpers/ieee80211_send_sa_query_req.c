/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/action.h"
#include "net80211/node.h"

extern int ieee80211_send_sa_query(struct net80211_node *, uint8_t, uint16_t);

int ieee80211_send_sa_query_req(struct net80211_node *ni, int arg1, int arg2, const uint16_t *trans_id)
{
    (void)arg1;
    (void)arg2;

    if (ni->pmf_enabled == 0)
        return -1;

    if ((ni->flags & NET80211_NODE_F_CONNECTED) == 0)
        return -1;

    return ieee80211_send_sa_query(
        ni, IEEE80211_ACTION_SA_QUERY_REQUEST, *trans_id);
}
