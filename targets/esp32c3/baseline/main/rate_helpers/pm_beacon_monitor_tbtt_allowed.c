/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern uint32_t pm_beacon_miss_exceeded_wakeup_disabled(uint32_t);
extern void **ptr_beacon_offset_funcs;

typedef int16_t pm_s16_alias __attribute__((__may_alias__));
typedef uint32_t (*pm_tbtt_hook)(uint32_t);

uint32_t pm_beacon_monitor_tbtt_allowed(uint32_t state_addr)
{
    uint32_t wakeup_disabled =
        pm_beacon_miss_exceeded_wakeup_disabled(state_addr);
    const volatile uint8_t *state =
        (const volatile uint8_t *)(uintptr_t)state_addr;
    uint32_t allowed = 1;

    if (wakeup_disabled != 0) {
        int32_t limit = *(const volatile pm_s16_alias *)(
            state + offsetof(struct pm, beacon_monitor_loss_threshold));
        int32_t missed = state[offsetof(struct pm, tbtt_index)];
        allowed = missed < limit - 1;
    }

    if (state[offsetof(struct pm, beacon_monitor_enable)] == 0 ||
        state[offsetof(struct pm, tbtt_quick_wake)] != 0 ||
        state[offsetof(struct pm, started)] == 0)
        return 0;

    int32_t interval = state[offsetof(struct pm, tbtt_period)];
    int32_t missed = state[offsetof(struct pm, tbtt_index)];
    if (missed == interval - 1)
        return 0;

    pm_tbtt_hook hook = (pm_tbtt_hook)ptr_beacon_offset_funcs[3];
    /* The indirect call leaves a0 set to the preceding call's result. */
    if (hook != 0 && hook(wakeup_disabled) != 0)
        return 0;

    return allowed;
}
