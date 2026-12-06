/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/timer.h"
#include "net80211/vap.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void mgd_probe_send_timeout_process(void);

int ieee80211_probe_send(struct net80211_timer_msg *msg)
{
    (void)msg;
    struct net80211_vap *sta = net80211_sta_vap();

    if (sta == NULL) {
        wifi_log(1u, 0x10000u, 3u, "%s mode switch cause sta destroyed",
                 "ieee80211_probe_send");
        return 0;
    }

    if (sta->bss == NULL) {
        wifi_log(1u, 0x10000u, 3u, "sta has disconnected from AP");
        return 0;
    }

    mgd_probe_send_timeout_process();
    return 1;
}
