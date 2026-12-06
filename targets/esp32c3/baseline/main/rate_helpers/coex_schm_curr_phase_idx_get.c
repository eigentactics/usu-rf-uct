/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_schm_curr_phase_idx_get(void)
{
    if (coex_schm_lock() != ESP_OK)
        return ESP_FAIL;

    int idx = coex_schm_env.phase_idx;
    coex_schm_unlock();
    return idx;
}
