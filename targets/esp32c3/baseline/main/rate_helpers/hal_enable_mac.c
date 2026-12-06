/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

void hal_enable_mac(uint32_t a0, uint32_t a1)
{
    volatile uint32_t *const control = (volatile uint32_t *)(uintptr_t)0x60033c00u;
    uint32_t value = *control;
    *control = value & ~UINT32_C(0xf0);
    *(volatile uint32_t *)(uintptr_t)WIFI_MAC_INT_ENA_REG = a0;
    *(volatile uint32_t *)(uintptr_t)WIFI_MAC_RX_DSCR_BASE_REG = a1;
}
