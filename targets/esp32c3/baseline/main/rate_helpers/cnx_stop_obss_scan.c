/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

int cnx_stop_obss_scan(void)
{
    struct net80211_node *bss = net80211_sta_vap()->bss;
    if (bss == NULL)
        return 0;

    g_osi_funcs_p->_timer_disarm(bss->obss_scan_timer);
    g_osi_funcs_p->_timer_done(bss->obss_scan_timer);

    return 0;
}
