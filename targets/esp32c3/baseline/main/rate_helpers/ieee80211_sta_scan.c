/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

extern uint16_t scannum;
extern void scan_reset_offchan_duration(void);
extern int cnx_sta_scan_cmd(void *, uint32_t, void *);

int ieee80211_sta_scan(void *arg, uint32_t flags)
{
    if (g_ic.sta_vif == NULL)
        return -1;

    scan_reset_offchan_duration();
    scannum = 0;
    return cnx_sta_scan_cmd(arg, flags, &g_ic.scan_ap_list);
}
