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
extern void ieee80211_send_mgmt(void *, uint32_t, uint32_t);

void sta_auth_open(struct net80211_node *ni, uint32_t unused1, uint32_t unused2,
                   uint32_t unused3, uint32_t sequence, uint32_t status)
{
    (void)unused1;
    (void)unused2;
    (void)unused3;

    if (ni == NULL || ni->vap == NULL)
        return;

    if (sequence != 2u) {
        wifi_log(1u, 4u, 4u, "invaild seq=%d", (int)sequence);
        ieee80211_sta_new_state(&g_ic, NET80211_S_INIT, 0xcab0u);
        return;
    }

    if (status == 13u) {
        g_ic.sta_security.dot11_authmode = 2u;
        wifi_log(1u, 4u, 4u, "invaild status %d in auth response, retry auth request",
                 (unsigned)status);
        ieee80211_send_mgmt(ni->vap->bss, 176u, 1u);
        return;
    }

    if (status != 0u) {
        wifi_log(1u, 4u, 4u, "invaild status %d in auth response",
                 (unsigned)status);
        ieee80211_sta_new_state(&g_ic, NET80211_S_INIT, status << 8);
        return;
    }

    ieee80211_sta_new_state(&g_ic, NET80211_S_ASSOC, 0u);
}
