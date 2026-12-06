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
extern void cnx_beacon_timeout_process(void *);

int ieee80211_beacon(struct net80211_timer_msg *msg)
{
    struct net80211_vap *sta = net80211_sta_vap();

    if (sta == NULL) {
        wifi_log(1u, 0x10000u, 3u,
                 "%s mode switch cause sta destroyed", __func__);
        return 0;
    }

    if (sta->bss == NULL) {
        /* The retail call passes __func__ although the format has no %s. */
        wifi_log(1u, 0x10000u, 3u,
                 "sta has disconnected from AP", __func__);
        return 0;
    }

    cnx_beacon_timeout_process(msg);
    return 1;
}
