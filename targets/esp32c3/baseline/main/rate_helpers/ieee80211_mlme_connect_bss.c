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
extern void ieee80211_sta_new_state(void *, uint32_t, uint32_t);

/* Keep the six-byte copy as a call to the external memcpy symbol. */
extern void *copy_bssid(void *, const void *, size_t) __asm__("memcpy");

void ieee80211_mlme_connect_bss(struct net80211_node *bss, uint32_t auth, uint32_t reconnect)
{
    struct net80211_vap *sta = net80211_sta_vap();

    sta->bss = bss;
    copy_bssid(sta->bssid, bss->macaddr, 6);

    /* The binary passes reconnect before auth, despite the format labels. */
    wifi_log(1, 4, 4, "connect_bss: auth=%d, reconnect=%d",
             (int)reconnect, (int)auth);

    if (reconnect != 0)
        ieee80211_sta_new_state(&g_ic, NET80211_S_AUTH, 176);
    else
        ieee80211_sta_new_state(&g_ic, NET80211_S_ASSOC, auth << 5);
}
