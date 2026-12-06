/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern void **ptr_beacon_offset_funcs;
extern void **g_osi_funcs_p;

extern void hal_get_sta_tsf(uint32_t *low, uint32_t *high);
extern uint64_t __umoddi3(uint64_t dividend, uint64_t divisor);
extern uint32_t pm_beacon_miss_exceeded_wakeup_disabled(void);
extern void pm_beacon_add_total_counter(void);
extern uint32_t pm_beacon_monitor_tbtt_allowed(uint32_t);
extern void pm_beacon_monitor_tbtt_start(uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef int16_t alias_s16 __attribute__((__may_alias__));
typedef uint32_t (*predicate_fn)(void);
typedef void (*timer_arm_fn)(void *, uint32_t, uint32_t);

uint32_t pm_enable_beacon_monitor_timer(uint32_t state)
{
    uint8_t *const p = (uint8_t *)(uintptr_t)state;
    volatile uint8_t *const bytes = p;
    void **table = *(void **volatile *)&ptr_beacon_offset_funcs;
    uint32_t delay =
        (uint32_t)bytes[offsetof(struct pm, beacon_monitor_loss_timeout)] << 10;
    predicate_fn use_tsf = (predicate_fn)((void *volatile *)table)[4];
    const uint32_t count = bytes[offsetof(struct pm, tbtt_index)];
    const uint32_t limit = bytes[offsetof(struct pm, tbtt_period)];
    uint32_t result = 0;

    if (use_tsf == 0 || use_tsf() == 0) {
        delay += (uint32_t)bytes[
            offsetof(struct pm, beacon_monitor_loss_timeout) + 1] << 10;
    } else {
        uint32_t low, high;
        hal_get_sta_tsf(&low, &high);

        const uint32_t offset = *(volatile alias_u32 *)(
            p + offsetof(struct pm, tbtt_ahead_time));
        const uint32_t adjustment = *(volatile alias_u32 *)(
            p + offsetof(struct pm, beacon_offset));
        const uint32_t period = *(volatile alias_u32 *)(
            p + offsetof(struct pm, beacon_interval));
        const uint64_t tsf = ((uint64_t)high << 32) | low;
        const uint64_t base = tsf + offset;
        const uint64_t adjusted = base + adjustment;
        const uint64_t boundary = adjusted - __umoddi3(base, period);

        if (boundary > tsf)
            delay += (uint32_t)(boundary - tsf);
    }

    if (bytes[offsetof(struct pm, beacon_monitor_enable)] == 0 ||
        bytes[offsetof(struct pm, tbtt_quick_wake)] != 0 ||
        bytes[offsetof(struct pm, started)] == 0)
        goto done;

    const uint32_t wakeup_disabled = pm_beacon_miss_exceeded_wakeup_disabled();
    volatile alias_s16 *const misses = (volatile alias_s16 *)(
        p + offsetof(struct pm, beacon_monitor_lost_count));
    const int32_t current = *misses;
    const int32_t threshold = *(volatile alias_s16 *)(
        p + offsetof(struct pm, beacon_monitor_loss_threshold));

    if (wakeup_disabled == 0 || current >= threshold) {
        if (wakeup_disabled != 0)
            *misses = 0;
        if (*misses >= threshold)
            goto done;
    }

    table = *(void **volatile *)&ptr_beacon_offset_funcs;
    predicate_fn inhibit = (predicate_fn)((void *volatile *)table)[3];
    if (inhibit != 0 && inhibit() != 0)
        goto done;

    pm_beacon_add_total_counter();
    table = *(void **volatile *)&g_osi_funcs_p;
    timer_arm_fn arm = (timer_arm_fn)((void *volatile *)table)[60];
    arm(p + offsetof(struct pm, beacon_monitor_timer), delay, 0);

    result = pm_beacon_monitor_tbtt_allowed(state);
    if (result != 0)
        pm_beacon_monitor_tbtt_start(state);

done:
    return limit - 1u == count ? 1u : result;
}
