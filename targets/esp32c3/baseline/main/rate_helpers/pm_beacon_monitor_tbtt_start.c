/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern void **ptr_beacon_offset_funcs;
extern void **g_osi_funcs_p;
extern uint64_t beacon_monitor_tbtt_time_1;

extern uint64_t tsf_hal_get_time(uint32_t);
extern uint64_t __umoddi3(uint64_t, uint64_t);

static uint32_t load_u32_le(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static int32_t load_i16_le(const uint8_t *p)
{
    int32_t value = (int32_t)p[0] | ((int32_t)p[1] << 8);
    return (value ^ 0x8000) - 0x8000;
}

uint32_t pm_beacon_monitor_tbtt_start(uint32_t arg)
{
    typedef uint32_t (*offset_callback_t)(uint32_t);
    typedef uint32_t (*timer_start_t)(uint32_t, uint32_t, uint32_t);

    const uint8_t *state = (const uint8_t *)(uintptr_t)arg;
    offset_callback_t offset_callback =
        (offset_callback_t)ptr_beacon_offset_funcs[4];

    uint32_t offset = 0;
    if (!offset_callback || offset_callback(arg) == 0) {
        offset = ((uint32_t)state[
                      offsetof(struct pm, beacon_monitor_delta_intr_early)] << 5) *
                 (uint32_t)load_i16_le(
                     state + offsetof(struct pm, beacon_monitor_lost_count));
    }
    offset += load_u32_le(state + offsetof(struct pm, tbtt_ahead_time));

    uint64_t now = tsf_hal_get_time(0);
    uint64_t shifted_now =
        now + load_u32_le(state + offsetof(struct pm, tbtt_ahead_time));
    int32_t limit = load_i16_le(
        state + offsetof(struct pm, beacon_monitor_loss_threshold));
    int32_t index = load_i16_le(
        state + offsetof(struct pm, beacon_monitor_lost_count));
    uint32_t period = load_u32_le(
        state + offsetof(struct pm, beacon_interval));
    uint64_t tbtt;

    if (index == limit - 1) {
        tbtt = shifted_now - __umoddi3(shifted_now, period);
    } else if (index > 0) {
        tbtt = beacon_monitor_tbtt_time_1 + period;
    } else {
        uint64_t adjusted_now = shifted_now +
            load_u32_le((const uint8_t *)&g_pm +
                        offsetof(struct pm, beacon_offset));
        tbtt = adjusted_now - __umoddi3(shifted_now, period);
    }

    beacon_monitor_tbtt_time_1 = tbtt;

    void **osi = g_osi_funcs_p;
    uint32_t timer = load_u32_le(
        state + offsetof(struct pm, beacon_monitor_tbtt_timer));
    timer_start_t timer_start = (timer_start_t)osi[60];
    uint32_t delay = period + (uint32_t)tbtt - offset - (uint32_t)now;
    return timer_start(timer, delay, 0);
}
