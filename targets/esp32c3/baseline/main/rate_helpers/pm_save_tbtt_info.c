/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern uint32_t pm_get_tbtt_count(uint32_t *, uint32_t *);

/* pm_tbtt_process() passes &g_pm. */
uint32_t pm_save_tbtt_info(struct pm *pm)
{
    uint32_t index;
    uint32_t period;
    uint32_t result = pm_get_tbtt_count(&index, &period);

    pm->tbtt_index = (uint8_t)index;
    pm->tbtt_period = (uint8_t)period;

    return result;
}
