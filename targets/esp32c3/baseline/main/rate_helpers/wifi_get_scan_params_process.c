/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/wifi_defs.h"

/*
 * app_scan_params: wifi_scan_default_params_t (scan_time.active.{min,max},
 * scan_time.passive, home_chan_dwell_time) followed by a halfword that the
 * log below prints as max_offchan.
 */
struct scan_default_params {
    uint32_t active_min;
    uint32_t active_max;
    uint32_t passive;
    uint8_t home_chan_dwell_time;
    uint8_t reserved_0d;
    uint16_t max_offchan;
};

_Static_assert(sizeof(struct scan_default_params) == 16, "app_scan_params size");

extern struct scan_default_params app_scan_params;
extern void wifi_log(int, int, int, const char *, ...);

extern void *scan_params_copy(void *, const void *, size_t) __asm__("memcpy");

/* arg3 is the caller's wifi_scan_default_params_t. */
int wifi_get_scan_params_process(void *arg)
{
    const struct wifi_ioctl_req *req = arg;
    uint8_t *sta = *(uint8_t *const volatile *)&g_ic.sta_vif;
    void *dest = *(void *const volatile *)&req->arg3.ptr;

    if (sta == NULL)
        return ESP_ERR_WIFI_CONN;

    scan_params_copy(dest, &app_scan_params, sizeof app_scan_params);

    uint16_t max_offchan = app_scan_params.max_offchan;
    uint8_t dwell = app_scan_params.home_chan_dwell_time;
    uint32_t passive = app_scan_params.passive;
    uint32_t active_min = app_scan_params.active_min;
    uint32_t active_max = app_scan_params.active_max;

    wifi_log(1, 8, 4, "Get scan duration defaults (in ms): min,max,passive,chan_dwell,max_offchan :(%u,%u,%u,%u,%u)",
             (unsigned)active_min, (unsigned)active_max, (unsigned)passive,
             (unsigned)dwell, (unsigned)max_offchan);
    return 0;
}
