/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/timer.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void cnx_connect_next_ap_timeout_process(void *);

int ieee80211_cnx_connect_next_ap(struct net80211_timer_msg *msg)
{
    if (g_ic.sta_vif == NULL) {
        wifi_log(1u, 0x10000u, 3u, "%s mode switch cause sta destroyed",
                 __func__);
        return 0;
    }

    cnx_connect_next_ap_timeout_process(msg);
    return 1;
}
