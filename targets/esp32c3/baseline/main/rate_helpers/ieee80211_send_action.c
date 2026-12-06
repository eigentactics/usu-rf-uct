/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/action.h"

extern int send_inval(uint8_t *, int, int, void *);
extern void *ba_send_action[3];
extern void *ht_send_action[1];
extern void *vendor_send_action[1];
extern void *sa_query_send_action[2];
extern void *public_send_action[34];

typedef int (*send_action_fn)(uint8_t *, int, int, void *);

int ieee80211_send_action(uint8_t *node, int category, int action, void *arg)
{
    void *handler;

    switch (category) {
    case IEEE80211_ACTION_CAT_BLOCK_ACK:
        if ((unsigned)action >= IEEE80211_ACTION_BLOCK_ACK_COUNT)
            goto invalid;
        handler = ba_send_action[action];
        break;
    case IEEE80211_ACTION_CAT_PUBLIC:
        if ((unsigned)action >= IEEE80211_ACTION_PUBLIC_COUNT)
            goto invalid;
        handler = public_send_action[action];
        break;
    case IEEE80211_ACTION_CAT_HT:
        if (action != 0)
            goto invalid;
        handler = ht_send_action[0];
        break;
    case IEEE80211_ACTION_CAT_SA_QUERY:
        if ((unsigned)action >= IEEE80211_ACTION_SA_QUERY_COUNT)
            goto invalid;
        handler = sa_query_send_action[action];
        break;
    case IEEE80211_ACTION_CAT_VENDOR:
        if (action != 0)
            goto invalid;
        handler = vendor_send_action[0];
        break;
    default:
        goto invalid;
    }

    if (!node || !handler)
        return 1;

    return ((send_action_fn)handler)(node, category, action, arg);

invalid:
    if (!node)
        return 1;

    return send_inval(node, category, action, arg);
}
