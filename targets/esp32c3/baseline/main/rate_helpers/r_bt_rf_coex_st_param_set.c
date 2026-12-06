/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_rf_coex_cfg_p;

uint32_t r_bt_rf_coex_st_param_set(uint32_t index, uint32_t value)
{
    if (index > 10u)
        return (uint32_t)-1;

    if (value == 0u)
        return (uint32_t)-2;

    uint32_t *cfg = bt_rf_coex_cfg_p;
    if (!cfg)
        return (uint32_t)-3;

    cfg[index] = value;
    return 0;
}
