/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

void hal_enable_sta_beacon_filter(void)
{
    volatile uint32_t *const int_ena =
        (volatile uint32_t *)(uintptr_t)WIFI_MAC_INT_ENA_REG;
    volatile uint32_t *const filter_reg =
        (volatile uint32_t *)(uintptr_t)0x600330a0u;

    *int_ena &= ~WIFI_MAC_INT_ENA_BEACON_FILTER;
    *int_ena |= WIFI_MAC_INT_ENA_BEACON_FILTER;
    *filter_reg |= UINT32_C(0x00000007);
}
