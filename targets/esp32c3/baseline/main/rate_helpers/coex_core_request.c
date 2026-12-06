/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_core_request(uint32_t requester, uint32_t event, uint32_t latency, uint32_t duration)
{
    uint32_t idx = coex_core_timer_idx_get(event);
    if (idx == COEX_TIMER_IDX_NONE)
        return ESP_ERR_INVALID_ARG;

    coex_hw_timer_set(idx, requester & 0xff, coex_pti_tab[event], latency, duration);
    coex_hw_timer_enable(idx);
    return ESP_OK;
}
