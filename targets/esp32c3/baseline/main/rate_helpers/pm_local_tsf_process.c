/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern void hal_get_sta_tsf(uint32_t *low, uint32_t *high);

/* Read the STA TSF into *tsf; a TSF that did not advance since the last
   call schedules a TBTT update. Returns 1 in that case. */
uint32_t pm_local_tsf_process(uint32_t tsf[2])
{
    hal_get_sta_tsf(&tsf[0], &tsf[1]);

    uint64_t now = ((uint64_t)tsf[1] << 32) | tsf[0];
    uint32_t nonincreasing = g_pm.last_tsf >= now;

    if (nonincreasing)
        g_pm.tbtt_update_pending = 1;

    g_pm.last_tsf = now;
    return nonincreasing;
}
