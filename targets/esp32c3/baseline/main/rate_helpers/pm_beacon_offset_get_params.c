/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "net80211/osi_funcs.h"
#include "pp/beacon_offset.h"
#include "pp/pm.h"

extern void wifi_log(int, int, int, const char *, ...);
extern uint32_t __fixunssfsi(float);

static uint32_t load_u32(const void *p)
{
    uint32_t value;
    __builtin_memcpy(&value, p, sizeof value);
    return value;
}

static float load_float(const void *p)
{
    float value;
    __builtin_memcpy(&value, p, sizeof value);
    return value;
}

void pm_beacon_offset_get_params(uint32_t total)
{
    struct pm_beacon_offset *const state = &s_pm_beacon_offset;
    const struct pm_beacon_offset_config *const config = &s_pm_beacon_offset_config;
    const uint32_t interval = g_pm.beacon_interval >> 10;
    const uint8_t count = (uint8_t)interval;
    uint16_t samples = 0;
    float average = 0.0f;

    pm_beacon_offset_get_average(0, count, &samples, &average);

    const uint16_t required = config->sample_period;
    if (required != samples || total < required) {
        wifi_log(6, 4096, 1, "calculate count error, %u, %u, %u",
                 (unsigned)required, (unsigned)samples, (unsigned)total);
        return;
    }

    struct pm_beacon_offset_params candidate;
    struct pm_beacon_offset_params best;
    void *(*volatile clear_block)(void *, int, size_t) = memset;
    void *(*volatile copy_block)(void *, const void *, size_t) = memcpy;

    clear_block(&candidate, 0, sizeof candidate);

    const float ratio = (float)(uint32_t)required / (float)total;
    const float scaled_interval = (float)((double)interval * 1.024);
    const float difference = average - scaled_interval;
    const float adjusted_interval = scaled_interval / ratio;
    candidate.interval = scaled_interval;
    candidate.initial_expected = difference + adjusted_interval;
    copy_block(&best, &candidate, sizeof best);

    float best_score = 0.0f;
    uint32_t best_rate_bits = 0;
    uint8_t best_before = 0;
    uint8_t best_after = 0;
    int found = 0;
    uint8_t before = (uint8_t)(count - 1);
    int limit = (int)count - (int)before;

    for (;;) {
        for (uint8_t i = 0; (int)i < limit; ++i) {
            pm_beacon_offset_get_expect(before, (uint8_t)(count - i),
                                        average, ratio, &candidate);
            const float score = candidate.score;
            if (score != 0.0f && (score <= best_score || best_score == 0.0f)) {
                copy_block(&best, &candidate, sizeof best);
                best_rate_bits = load_u32(&candidate.probability);
                best_before = candidate.first_bin;
                best_after = candidate.bin_count;
                best_score = score;
                found = 1;
            }
        }

        ++limit;
        if (before == 0)
            break;
        --before;
    }

    if (found) {
        g_pm.beacon_offset = (uint32_t)best_before << 10;
        const uint32_t window = (g_pm.beacon_duration >> 10) + 1u + best_after;
        g_pm.beacon_monitor_loss_timeout = (uint8_t)(window > 255u ? 255u : window);
        state->calc_finished = 1;

        const float best_rate = load_float(&best_rate_bits);
        const uint8_t percent = (uint8_t)__fixunssfsi(best_rate * 100.0f);
        if (percent < config->standard) {
            g_pm.beacon_drop_active = 1;
            const uint8_t delay = config->resample_period;
            if (delay != 0 && g_pm_cfg.beacon_drop == WIFI_BEACON_DROP_AUTO) {
                g_osi_funcs_p->_timer_arm(&state->resample_timer,
                                          (uint32_t)delay * 3600000u, 0);
            }
        }
    } else {
        state->calc_finished = 0;
    }

    best.probability = load_float(&best_rate_bits);
    best.first_bin = best_before;
    best.bin_count = best_after;
    best.score = best_score;
    state->log_flags |= PM_BEACON_OFFSET_LOG_RESULT;
    copy_block(&state->result, &best, sizeof best);
    state->result.ratio = ratio;
}
