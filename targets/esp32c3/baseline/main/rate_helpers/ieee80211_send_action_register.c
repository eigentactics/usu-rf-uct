/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/action.h"

extern void *ba_send_action[3];
extern void *ht_send_action[1];
extern void *vendor_send_action[1];
extern void *sa_query_send_action[2];
extern void *public_send_action[34];

int ieee80211_send_action_register(int category, int action, void *handler)
{
    unsigned int index = (unsigned int)action;

    switch (category) {
    case IEEE80211_ACTION_CAT_BLOCK_ACK:
        if (index >= IEEE80211_ACTION_BLOCK_ACK_COUNT)
            return -1;
        ba_send_action[index] = handler;
        return 0;

    case IEEE80211_ACTION_CAT_PUBLIC:
        if (index >= IEEE80211_ACTION_PUBLIC_COUNT)
            return -1;
        public_send_action[index] = handler;
        return 0;

    case IEEE80211_ACTION_CAT_HT:
        if (index != 0u)
            return -1;
        ht_send_action[0] = handler;
        return 0;

    case IEEE80211_ACTION_CAT_SA_QUERY:
        if (index >= IEEE80211_ACTION_SA_QUERY_COUNT)
            return -1;
        sa_query_send_action[index] = handler;
        return 0;

    case IEEE80211_ACTION_CAT_VENDOR:
        if (index != 0u)
            return -1;
        vendor_send_action[0] = handler;
        return 0;

    default:
        return -1;
    }
}
