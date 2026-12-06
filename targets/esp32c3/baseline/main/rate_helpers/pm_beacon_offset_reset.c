/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <string.h>
#include "net80211/osi_funcs.h"
#include "pp/beacon_offset.h"
#include "pp/pm.h"

void pm_beacon_offset_reset(void)
{
    struct pm_beacon_offset *const state = &s_pm_beacon_offset;
    uint16_t *const samples = state->samples;

    state->sample_count = 0;
    g_pm.beacon_offset = 0;
    g_pm.beacon_monitor_loss_timeout = g_pm_cfg.beacon_monitor.loss_timeout;

    if (samples != NULL) {
        g_osi_funcs_p->_free(samples);
        state->samples = NULL;
    }

    state->total_count = 0;
    state->loss_count = 0;
    memset(&state->result, 0, sizeof state->result);
    state->unstable_pending = 0;
    state->calc_finished = 0;
    g_pm.beacon_drop_active = 0;
}
