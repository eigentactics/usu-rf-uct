/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "pp/beacon_offset.h"
#include "pp/pm.h"

extern void wifi_event_post(int, void *, uint32_t);
extern void wifi_log(int, int, int, const char *, ...);

static uint64_t load_u64(const void *p)
{
    uint64_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

void pm_beacon_offset_check(uint64_t *tsf, uint32_t time)
{
    struct pm_beacon_offset *const state = &s_pm_beacon_offset;
    const struct pm_beacon_offset_config *const config = &s_pm_beacon_offset_config;
    const uint16_t interval = config->sample_period;

    if (interval == 0)
        return;

    if (state->calc_finished != 0) {
        const uint32_t threshold =
            (uint32_t)((int32_t)g_pm.beacon_monitor_loss_threshold * (int32_t)interval);

        if (state->total_count >= threshold) {
            float rate = pm_beacon_offset_get_rx_beacon_success_rate();
            const float reference = state->result.probability;

            if (!(reference * 0.5f < rate)) {
                state->unstable_pending = 0;
                wifi_event_post(WIFI_EVENT_STA_BEACON_OFFSET_UNSTABLE,
                                &rate, sizeof rate);
            } else {
                const float margin = (float)config->difference / 100.0f;

                if (reference - margin < rate) {
                    state->unstable_pending = 0;
                } else if (state->unstable_pending != 0) {
                    state->unstable_pending = 0;
                    wifi_event_post(WIFI_EVENT_STA_BEACON_OFFSET_UNSTABLE,
                                    &rate, sizeof rate);
                } else {
                    wifi_log(6, 4096, 4, "first beacon unstable period: %.4f",
                             (double)rate);
                    state->unstable_pending = 1;
                }
            }

            state->loss_count = 0;
            state->total_count = 0;
        }
    }

    if ((state->log_flags & PM_BEACON_OFFSET_LOG_SAMPLE) != 0) {
        const uint64_t timestamp = tsf != 0 ? load_u64(tsf) : 0;
        const uint64_t elapsed = (uint64_t)time - g_pm.last_tbtt_time;

        /* Retail's format reads only the low word of the 64-bit elapsed time. */
        wifi_log(6, 4096, 4, "%llu:%lu",
                 (unsigned long long)timestamp, (unsigned long long)elapsed);
    }

    if ((state->log_flags & PM_BEACON_OFFSET_LOG_RESULT) != 0) {
        const char *const status = state->calc_finished != 0 ? "finished" : "failed";
        const uint32_t period = (uint32_t)g_pm.beacon_monitor_loss_timeout << 10;
        const double probability = (double)state->result.probability;
        const double ratio = (double)state->result.ratio;

        wifi_log(6, 4096, 3, "[calculation %s] offset: %lu, timeout: %lu, x: %.4f, p: %.4f, bl: %lu",
                 status, g_pm.beacon_offset, period, ratio, probability,
                 g_pm.beacon_duration);

        const struct pm_beacon_offset_params *const result = &state->result;

        wifi_log(6, 4096, 4, "e: %.4f, edp: %.4f, a: %.4f, s: %u, d: %u, c: %u\n",
                 (double)result->expected, (double)result->score,
                 (double)result->average, (unsigned)result->first_bin,
                 (unsigned)result->bin_count, (unsigned)result->sample_count);
    }

    state->log_flags = 0;
}
