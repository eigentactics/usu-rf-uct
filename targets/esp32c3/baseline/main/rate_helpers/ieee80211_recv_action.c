/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/action.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int recv_inval(uint8_t *, const uint8_t *, const uint8_t *,
                      const uint8_t *);

extern void *ba_recv_action[3];
extern void *ht_recv_action[1];
extern void *sa_query_recv_action[2];
extern void *vendor_recv_action[1];
extern void *public_recv_action[34];

typedef int (*recv_action_fn)(uint8_t *, const uint8_t *, const uint8_t *,
                              const uint8_t *);

int ieee80211_recv_action(uint8_t *arg0, const uint8_t *arg1,
                          const uint8_t *body, const uint8_t *arg3)
{
    void *handler;
    unsigned action;

    if (arg0 == 0) {
        wifi_log(1u, 0x800u, 1u, "%s %d\n", "ieee80211_action.c", 437);
        for (;;) {
        }
    }

    switch (body[0]) {
    case IEEE80211_ACTION_CAT_BLOCK_ACK:
        action = body[1];
        if (action >= IEEE80211_ACTION_BLOCK_ACK_COUNT)
            return recv_inval(arg0, arg1, body, arg3);
        handler = ba_recv_action[action];
        break;

    case IEEE80211_ACTION_CAT_PUBLIC:
        action = body[1];
        if (action >= IEEE80211_ACTION_PUBLIC_COUNT)
            return recv_inval(arg0, arg1, body, arg3);
        handler = public_recv_action[action];
        break;

    case IEEE80211_ACTION_CAT_HT:
        if (body[1] != 0)
            return recv_inval(arg0, arg1, body, arg3);
        handler = ht_recv_action[0];
        break;

    case IEEE80211_ACTION_CAT_SA_QUERY:
        action = body[1];
        if (action >= IEEE80211_ACTION_SA_QUERY_COUNT)
            return recv_inval(arg0, arg1, body, arg3);
        handler = sa_query_recv_action[action];
        break;

    case IEEE80211_ACTION_CAT_VENDOR:
        handler = vendor_recv_action[0];
        break;

    default:
        return recv_inval(arg0, arg1, body, arg3);
    }

    if (handler == 0)
        return 0;

    return ((recv_action_fn)handler)(arg0, arg1, body, arg3);
}
