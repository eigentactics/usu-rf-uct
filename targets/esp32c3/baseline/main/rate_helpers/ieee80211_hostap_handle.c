/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/timer.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void hostap_handle_timer_process(void *);

int ieee80211_hostap_handle(struct net80211_timer_msg *msg)
{
    if (g_ic.ap_vif == NULL) {
        wifi_log(1u, 0x10000u, 3u, "%s mode switch cause ap destroyed",
                 __func__);
        return 0;
    }

    hostap_handle_timer_process(msg->arg);
    return 1;
}
