/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/osi_funcs.h"
#include "pp/beacon_offset.h"
#include "pp/mac_regs.h"
#include "pp/pm.h"

/* Bin one beacon's arrival offset (us after TBTT) while sampling is active. */
void pm_beacon_offset_sample(uint32_t offset)
{
    struct pm_beacon_offset *const state = &s_pm_beacon_offset;

    if (state->sample_count == 0)
        return;

    const uint64_t tbtt = g_pm.last_tbtt_time;
    if (tbtt == 0 || tbtt == s_pm_bcn_prev_last_tbtt_time)
        return;

    const uint32_t tbtt_lo = (uint32_t)tbtt;
    s_pm_bcn_prev_last_tbtt_time = tbtt_lo;
    state->log_flags |= PM_BEACON_OFFSET_LOG_SAMPLE;

    /* Count the TBTTs since the last one binned; RV32 DIVU yields all ones
       for a zero interval. */
    const uint32_t interval = g_pm.beacon_interval;
    const uint32_t elapsed = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG) - tbtt_lo;
    const uint32_t skipped = interval != 0 ? elapsed / interval : UINT32_MAX;
    const uint32_t total = s_pm_bcn_total_tbtt_count + 1u + skipped;
    s_pm_bcn_total_tbtt_count = total;

    state->samples[offset >> 10]++;

    if (--state->sample_count != 0)
        return;

    pm_beacon_offset_get_params(total);

    s_pm_bcn_total_tbtt_count = 0;
    g_osi_funcs_p->_free(state->samples);
    state->samples = NULL;
}
