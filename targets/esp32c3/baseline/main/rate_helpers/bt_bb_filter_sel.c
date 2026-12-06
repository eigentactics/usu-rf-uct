/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void bt_bb_filter_sel(void)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x6001104CU;
    *reg = *reg | 0x10U;
}
