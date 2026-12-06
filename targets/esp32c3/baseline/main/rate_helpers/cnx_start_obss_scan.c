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

extern int cnx_can_do_obss_scan(void);
extern void cnx_obss_scan_timeout(void);
extern void wifi_log(int, int, int, const char *, ...);

static uint32_t obss_interval(const struct net80211_node *bss)
{
    uint32_t hi = bss->obss_trigger_interval[1];
    uint32_t lo = bss->obss_trigger_interval[0];
    return (hi << 8) | lo;
}

int cnx_start_obss_scan(void)
{
    if (!cnx_can_do_obss_scan()) {
        wifi_log(1, 8, 4, "start obss scan: obss scan is stopped");
        return 0;
    }

    struct net80211_node *bss = net80211_sta_vap()->bss;
    void (*timer_setfn)(void *, void *, void *) = g_osi_funcs_p->_timer_setfn;

    bss->obss_intolerant_chans = 0;
    bss->obss_coex_info = 0;
    timer_setfn(bss->obss_scan_timer, (void *)cnx_obss_scan_timeout, NULL);

    if (obss_interval(bss) == 0) {
        bss->obss_trigger_interval[0] = 120;
        bss->obss_trigger_interval[1] = 0;
        wifi_log(1, 8, 4, "start obss scan, set default trigger interval to 120s");
    }

    wifi_log(1, 1, 3, "start obss scan, interval: %d",
             (unsigned int)obss_interval(bss));

    uint32_t delay = obss_interval(bss) * 1000u;
    g_osi_funcs_p->_timer_arm(bss->obss_scan_timer, delay, 0);

    return 0;
}
