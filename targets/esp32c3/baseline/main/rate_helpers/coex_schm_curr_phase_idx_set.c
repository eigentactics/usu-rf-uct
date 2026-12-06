/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_schm_curr_phase_idx_set(int idx)
{
    if (coex_schm_lock() != ESP_OK)
        return ESP_FAIL;

    int result = ESP_FAIL;
    const struct coex_schm_scheme *scheme = coex_schm_env.scheme;

    if (scheme != NULL) {
        int count = scheme->phase_num;

        /* A looping Wi-Fi scheme wraps from the end back to phase 0. */
        if (coex_schm_env.wifi_status == COEX_SCHM_WIFI_ST_LOOP && idx == count)
            idx = 0;

        if (idx < count) {
            coex_schm_env.phase_idx = (uint8_t)idx;
            result = ESP_OK;
        }
    }

    coex_schm_phase_cb_t bt_cb = coex_schm_env.bt_cb;
    coex_schm_unlock();

    if (result == ESP_OK && bt_cb != NULL)
        bt_cb(0);

    return result;
}
