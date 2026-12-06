/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/action.h"

extern void *ba_recv_action[3];
extern void *ht_recv_action[1];
extern void *sa_query_recv_action[2];
extern void *vendor_recv_action[1];
extern void *public_recv_action[34];

int ieee80211_recv_action_register(int category, int action, void *handler)
{
    switch (category) {
    case IEEE80211_ACTION_CAT_BLOCK_ACK:
        if ((unsigned int)action >= IEEE80211_ACTION_BLOCK_ACK_COUNT)
            return -1;
        ba_recv_action[action] = handler;
        break;
    case IEEE80211_ACTION_CAT_PUBLIC:
        if ((unsigned int)action >= IEEE80211_ACTION_PUBLIC_COUNT)
            return -1;
        public_recv_action[action] = handler;
        break;
    case IEEE80211_ACTION_CAT_HT:
        if (action != 0)
            return -1;
        ht_recv_action[0] = handler;
        break;
    case IEEE80211_ACTION_CAT_SA_QUERY:
        if ((unsigned int)action >= IEEE80211_ACTION_SA_QUERY_COUNT)
            return -1;
        sa_query_recv_action[action] = handler;
        break;
    case IEEE80211_ACTION_CAT_VENDOR:
        if (action != 0)
            return -1;
        vendor_recv_action[0] = handler;
        break;
    default:
        return -1;
    }

    return 0;
}
