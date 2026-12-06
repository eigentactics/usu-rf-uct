/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ieee80211_sta_new_state(struct ieee80211com *, uint32_t, uint32_t);

void sta_auth_ft(struct net80211_node *ni, uint32_t arg1, uint32_t arg2,
                 uint32_t arg3, uint32_t sequence, uint32_t status)
{
    (void)arg1;
    (void)arg2;
    (void)arg3;

    if (ni == NULL || ni->vap == NULL)
        return;

    if (sequence == 2) {
        ieee80211_sta_new_state(&g_ic, NET80211_S_ASSOC, 0);
    } else {
        wifi_log(1, 4, 4, "invaild seq=%d or status %d", (int)sequence, (int)status);
        ieee80211_sta_new_state(&g_ic, NET80211_S_INIT, 0xcab0);
    }
}
