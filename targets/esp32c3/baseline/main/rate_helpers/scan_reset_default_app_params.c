/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/scan.h"

extern uint32_t s_current_max_scan_duration;
extern void scan_set_global_scan_times(void);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

void scan_reset_default_app_params(void)
{
    app_scan_params.active_max = 120;
    app_scan_params.passive = 360;
    app_scan_params.home_chan_dwell_time = 30;
    app_scan_params.active_min = 0;
    app_scan_params.max_offchan_duration_ms = 0;
    s_current_max_scan_duration = 0;

    scan_set_global_scan_times();

    wifi_log(1u, 8u, 4u, "Reset scan defaults in ms : min,max,passive,chan_dwell,max_offchan :(%u,%u,%u,%u,%u)",
             0, 120, 360, 30, 0);
}
