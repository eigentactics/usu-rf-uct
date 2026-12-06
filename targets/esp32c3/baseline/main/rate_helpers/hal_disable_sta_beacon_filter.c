/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

void hal_disable_sta_beacon_filter(void)
{
    volatile uint32_t *const reg_a0 =
        (volatile uint32_t *)(uintptr_t)0x600330a0u;
    volatile uint32_t *const int_ena =
        (volatile uint32_t *)(uintptr_t)WIFI_MAC_INT_ENA_REG;

    uint32_t value = *reg_a0;
    *reg_a0 = value & UINT32_C(0xfffffff8);

    value = *int_ena;
    *int_ena = value & ~WIFI_MAC_INT_ENA_BEACON_FILTER;
}
