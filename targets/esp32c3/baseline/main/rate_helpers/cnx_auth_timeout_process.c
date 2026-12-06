/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/vap.h"

extern void wifi_log(int, int, int, const char *, ...);
extern void ieee80211_sta_new_state(struct ieee80211com *, int, int);

void cnx_auth_timeout_process(void)
{
    wifi_log(1, 4, 4, "auth timeout");
    ieee80211_sta_new_state(&g_ic, NET80211_S_INIT, 512);
}
