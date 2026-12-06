/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/action.h"
#include "net80211/node.h"

extern int ieee80211_send_action(struct net80211_node *, int, int, void *);

int ieee80211_recv_sa_query_req(struct net80211_node *ctx, const uint8_t *arg1,
                               const uint8_t *body, const uint8_t *arg3)
{
    (void)arg1;
    (void)arg3;

    if (ctx->pmf_enabled == 0 ||
        (((const uint8_t *)ctx)[offsetof(struct net80211_node, flags)] &
         NET80211_NODE_F_CONNECTED) == 0)
        return -1;

    return ieee80211_send_action(ctx, IEEE80211_ACTION_CAT_SA_QUERY,
                                 IEEE80211_ACTION_SA_QUERY_RESPONSE,
                                 (void *)(body + offsetof(
                                     struct net80211_sa_query_body,
                                     transaction_id)));
}
