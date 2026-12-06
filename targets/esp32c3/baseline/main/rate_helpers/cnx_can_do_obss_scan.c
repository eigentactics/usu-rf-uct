/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/vap.h"

extern void wifi_log(int, int, int, const char *, ...);

int cnx_can_do_obss_scan(void)
{
    const struct net80211_vap *sta = net80211_sta_vap();

    if ((g_ic.ht2040_flags & NET80211_IC_HT2040_COEX_ENABLED) == 0) {
        wifi_log(1, 8, 4, "obss scan is disabled");
        return 0;
    }

    if (sta == NULL) {
        wifi_log(1, 8, 4, "obss scan stop: sta not start");
        return 0;
    }

    if (sta->state != NET80211_S_RUN) {
        wifi_log(1, 8, 4, "obss scan stop: sta state %d not run", (int)sta->state);
        return 0;
    }

    if (sta->bss != NULL)
        return 1;

    wifi_log(1, 8, 4, "obss scan stop: sta not connect to ap");
    return 0;
}
