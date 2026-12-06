/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/vap.h"

extern void wifi_log(int, int, int, const char *, ...);
extern int cnx_obss_scan(void);

void cnx_obss_scan_timeout(void)
{
    const struct net80211_vap *sta = net80211_sta_vap();
    if (sta == NULL) {
        wifi_log(1, 8, 4, "obss scan stop: sta not start");
        return;
    }

    if (sta->state != NET80211_S_RUN) {
        wifi_log(1, 8, 4, "obss scan stop: sta state %d not run", (int)sta->state);
        return;
    }

    if (sta->bss == NULL) {
        wifi_log(1, 8, 4, "obss scan stop: sta not connect to ap");
        return;
    }

    wifi_log(1, 1, 3, "obss scan timeout: scan begin");
    (void)cnx_obss_scan();
}
