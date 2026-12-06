/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

/* One bit per enum coex_schm_st_type whose status is non-zero. */
uint32_t coex_schm_status_bitmap_get(void)
{
    return (uint32_t)(coex_schm_env.wifi_status != 0) << COEX_SCHM_ST_TYPE_WIFI |
           (uint32_t)(coex_schm_env.ble_status != 0) << COEX_SCHM_ST_TYPE_BLE |
           (uint32_t)(coex_schm_env.bt_status != 0) << COEX_SCHM_ST_TYPE_BT |
           (uint32_t)(coex_schm_env.external_coex_status != 0) << COEX_SCHM_ST_TYPE_EXTERNAL_COEX |
           (uint32_t)(coex_schm_env.i154_status != 0) << COEX_SCHM_ST_TYPE_I154;
}
