/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_rf_pwr_tbl_desc[12];

uint32_t r_rf_pwr_tbl_get(void)
{
    return (uint32_t)(uintptr_t)g_rf_pwr_tbl_desc;
}
