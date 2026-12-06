/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

const struct coex_schm_phase *coex_schm_get_phase_by_idx(int idx)
{
    if (coex_schm_lock() != ESP_OK)
        return NULL;

    const struct coex_schm_scheme *scheme = coex_schm_env.scheme;
    const struct coex_schm_phase *phase = NULL;

    if (scheme != NULL && idx < scheme->phase_num)
        phase = &scheme->phase[idx];

    coex_schm_unlock();
    return phase;
}
