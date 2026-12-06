/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *bt_rf_coex_cfg_p;

uint32_t r_bt_rf_coex_st_param_get(uint32_t index)
{
    if (index > 10u)
        return 0;

    const unsigned char *cfg = bt_rf_coex_cfg_p;
    if (cfg == NULL)
        return 0;

    uint32_t value;
    memcpy(&value, cfg + index * sizeof(value), sizeof(value));
    return value;
}
