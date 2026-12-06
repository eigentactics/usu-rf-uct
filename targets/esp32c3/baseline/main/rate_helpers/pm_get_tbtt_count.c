/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern uint64_t hal_tsf_get_tbttstart(void);
extern void tsf_hal_get_tbtt_interval(uint32_t index, uint32_t *interval);
extern void hal_get_sta_tsf(uint32_t *low, uint32_t *high);

extern uint64_t __umoddi3(uint64_t dividend, uint64_t divisor);
extern uint64_t __udivdi3(uint64_t dividend, uint64_t divisor);

uint32_t pm_get_tbtt_count(uint32_t *count_out, uint32_t *period_out)
{
    uint64_t tbtt_start = hal_tsf_get_tbttstart();
    uint32_t interval = 0;
    uint32_t tsf_low, tsf_high;

    tsf_hal_get_tbtt_interval(0, &interval);
    hal_get_sta_tsf(&tsf_low, &tsf_high);

    uint64_t tsf = ((uint64_t)tsf_high << 32) | tsf_low;
    uint64_t adjusted = tsf + g_pm.tbtt_ahead_time;
    uint32_t step = g_pm.beacon_interval;
    uint64_t shifted = adjusted + g_pm.beacon_offset;

    uint64_t remainder = __umoddi3(adjusted, step);
    uint32_t count = (uint32_t)__udivdi3(shifted - remainder - tbtt_start,
                                         step);
    uint32_t period = interval < step ? 1u : interval / step;

    *count_out = count % period;
    *period_out = period;
    return count;
}
