/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

extern void wifi_log(int, int, int, const char *, ...);
extern void cnx_start_obss_scan(void);
extern void cnx_stop_obss_scan(void);

int wifi_ioctl_ht2040_set(const uint8_t *arg)
{
    if (arg[0] != 0) {
        wifi_log(1, 1, 3, "enable ht2040 coex");
        g_ic.ht2040_flags |= NET80211_IC_HT2040_COEX_ENABLED;
        cnx_start_obss_scan();
    } else {
        wifi_log(1, 1, 3, "disable ht2040 coex");
        g_ic.ht2040_flags &= ~NET80211_IC_HT2040_COEX_ENABLED;
        cnx_stop_obss_scan();
    }
    return 0;
}
