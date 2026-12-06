/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

uint32_t hal_disable_mac(void)
{
    volatile uint32_t *const reg_3c00 = (volatile uint32_t *)(uintptr_t)0x60033c00u;
    volatile uint32_t *const int_ena = (volatile uint32_t *)(uintptr_t)WIFI_MAC_INT_ENA_REG;
    volatile uint32_t *const reg_3c38 = (volatile uint32_t *)(uintptr_t)0x60033c38u;
    volatile uint32_t *const reg_3c24 = (volatile uint32_t *)(uintptr_t)0x60033c24u;

    *reg_3c00 = *reg_3c00 | 0xf0u;
    uint32_t previous = *int_ena;
    *int_ena = 0;
    *reg_3c38 = 0;
    *reg_3c24 = 0;
    return previous;
}
