/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/scan.h"
#include "net80211/wifi_defs.h"

extern void scan_set_max_offchan_duration(uint16_t);
extern void scan_set_global_scan_times(void);

/*
 * Validate and store new default scan parameters
 * (esp_wifi_set_scan_parameters()). Zero active.max, passive and
 * home_chan_dwell_time select 120 ms, 360 ms and 30 ms; times are limited
 * to 1500 ms, the dwell time to 30..150 ms and max_offchan_duration_ms to
 * 4500 ms.
 */
int scan_set_default_params(struct net80211_scan_default_params *params)
{
    uint32_t active_max = params->active_max;
    if (active_max == 0)
        params->active_max = 120;
    else if (active_max > 1500)
        return ESP_ERR_INVALID_ARG;

    uint32_t active_min = params->active_min;
    if (active_min != 0 && active_min > params->active_max)
        return ESP_ERR_INVALID_ARG;

    uint32_t passive = params->passive;
    if (passive == 0)
        params->passive = 360;
    else if (passive > 1500)
        return ESP_ERR_INVALID_ARG;

    uint8_t dwell = params->home_chan_dwell_time;
    if (dwell == 0)
        params->home_chan_dwell_time = 30;
    else if ((uint8_t)(dwell - 30) > 120)
        return ESP_ERR_INVALID_ARG;

    uint16_t offchan = params->max_offchan_duration_ms;
    if (offchan > 4500)
        return ESP_ERR_INVALID_ARG;

    app_scan_params.active_min = active_min;
    passive = params->passive;
    active_max = params->active_max;
    app_scan_params.passive = passive;
    dwell = params->home_chan_dwell_time;
    app_scan_params.max_offchan_duration_ms = offchan;
    offchan = params->max_offchan_duration_ms;
    app_scan_params.active_max = active_max;
    app_scan_params.home_chan_dwell_time = dwell;

    scan_set_max_offchan_duration(offchan);
    scan_set_global_scan_times();
    return ESP_OK;
}
