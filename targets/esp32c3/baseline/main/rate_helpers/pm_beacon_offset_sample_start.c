/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/osi_funcs.h"
#include "pp/beacon_offset.h"
#include "pp/pm.h"

extern void wifi_log(int, int, int, const char *, ...);

void pm_beacon_offset_sample_start(void)
{
    if (s_pm_beacon_offset.sample_count != 0 ||
        s_pm_beacon_offset_config.sample_period == 0) {
        return;
    }

    pm_beacon_offset_reset();

    const uint32_t bins = g_pm.beacon_interval >> 10;
    if (bins > 255u) {
        wifi_log(6, 4096, 3, "bcn sample terminated due to too large beacon interval");
        return;
    }

    const size_t size = bins * sizeof *s_pm_beacon_offset.samples;
    uint16_t *samples = g_osi_funcs_p->_malloc(size);
    s_pm_beacon_offset.samples = samples;

    if (samples == NULL) {
        wifi_log(6, 4096, 1, "m f bcn sample");
        return;
    }

    memset(samples, 0, size);
    s_pm_beacon_offset.sample_count = s_pm_beacon_offset_config.sample_period;
    g_osi_funcs_p->_timer_disarm(&s_pm_beacon_offset.resample_timer);
}
