/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint32_t *bt_rf_coex_cfg_p;

uint32_t r_bt_rf_coex_st_param_get(uint32_t index)
{
    if (index > 10u)
        return 0;

    const uint32_t *cfg = bt_rf_coex_cfg_p;
    return cfg ? cfg[index] : 0;
}
