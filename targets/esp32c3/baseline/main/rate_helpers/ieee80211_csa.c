/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/timer.h"

extern void cnx_csa_fn_process(void *);

int ieee80211_csa(struct net80211_timer_msg *msg)
{
    if (g_ic.csa_in_progress == 0)
        return 0;

    cnx_csa_fn_process(msg);
    return 1;
}
