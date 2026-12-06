/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ht.h"

int addba_get_rap_from_private(struct net80211_node *ni, void *private_data,
                               struct ieee80211_rx_ampdu **out_rap)
{
    if (ni == NULL || private_data == NULL)
        return -1;

    for (int i = 0; i < IEEE80211_BA_NUM_TID; ++i) {
        struct ieee80211_rx_ampdu *rap = ni->rx_ampdu[i];
        if (rap == NULL)
            continue;

        if (rap->rxa_private == private_data) {
            *out_rap = rap;
            return i;
        }
    }

    return -1;
}
