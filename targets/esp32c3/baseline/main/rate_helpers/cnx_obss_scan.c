/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/ic.h"

extern uint8_t cnx_obss_scan_ic[] __asm__("g_ic");
extern int cnx_can_do_obss_scan(void);
extern void cnx_obss_scan_done_cb(void);
extern void scan_cancel(void);
extern void scan_remove_probe_ssid(uint32_t);
extern void scan_add_probe_ssid(uint32_t, void *, uint32_t, uint32_t);
extern void scan_remove_bssid(void);
extern void scan_set_act_duration(uint32_t, uint32_t);
extern int scan_start(uint32_t, uint32_t, void *, void *);
extern void wifi_log(int, int, int, const char *, ...);

int cnx_obss_scan(void)
{
    if (cnx_can_do_obss_scan() == 0) {
        wifi_log(1, 8, 4, "obss scan: can't do obss scan");
        return 0;
    }

    scan_cancel();
    scan_remove_probe_ssid(0);
    scan_add_probe_ssid(1, NULL, 0, 2);
    scan_remove_bssid();
    scan_set_act_duration(0, 120);

    int ret = scan_start(
        271, 0, (void *)cnx_obss_scan_done_cb,
        cnx_obss_scan_ic + offsetof(struct ieee80211com, scan_ap_list));
    if (ret != 0) {
        wifi_log(1, 8, 4, "obss scan: start failed, ret=%d", ret);
        return -1;
    }

    wifi_log(1, 8, 4, "obss scan: start obss scan success");
    return 0;
}
