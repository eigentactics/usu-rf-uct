/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/scan.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int scan_set_default_params(struct net80211_scan_default_params *);

int wifi_sta_set_scan_default_params(struct net80211_scan_default_params *params)
{
    const struct net80211_vap *sta = net80211_sta_vap();

    if (gScanStruct.ss_state & NET80211_SCAN_SS_RUNNING) {
        wifi_log(1, 4, 1, "sta is scanning, return error");
        return ESP_ERR_INVALID_STATE;
    }

    if (sta != NULL && sta->connect_status == 1u) {
        wifi_log(1, 4, 1, "sta is connecting, return error");
        return ESP_ERR_INVALID_STATE;
    }

    int result = scan_set_default_params(params);

    uint16_t max_offchan = app_scan_params.max_offchan_duration_ms;
    unsigned dwell = app_scan_params.home_chan_dwell_time;
    uint32_t passive = app_scan_params.passive;
    uint32_t active_max = app_scan_params.active_max;
    uint32_t active_min = app_scan_params.active_min;

    wifi_log(1, 8, 4, "Set scan defaults in ms : min,max,passive,chan_dwell,max_offchan :(%u,%u,%u,%u,%u)",
             (unsigned)active_min, (unsigned)active_max, (unsigned)passive,
             dwell, (unsigned)max_offchan);
    return result;
}
