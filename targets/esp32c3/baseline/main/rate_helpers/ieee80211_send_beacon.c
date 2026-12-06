/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/timer.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ieee80211_hostap_send_beacon_process(uint32_t);

int ieee80211_send_beacon(struct net80211_timer_msg *msg)
{
    (void)msg;
    if (g_ic.ap_vif == NULL) {
        wifi_log(1u, 0x10000u, 3u, "%s mode switch cause ap destroyed",
                 "ieee80211_send_beacon");
        return 0;
    }

    ieee80211_hostap_send_beacon_process(0);
    return 1;
}
