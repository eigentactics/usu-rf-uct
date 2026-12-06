/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

extern void hal_set_rx_active_pti(uint32_t);
extern void hal_set_rx_ack_pti(uint32_t);
extern void hal_set_wifi_default_pti(uint32_t);

void hal_deinit(void)
{
    volatile uint32_t *const reg_332b8 = (volatile uint32_t *)(uintptr_t)0x600332b8u;
    volatile uint32_t *const int_ena = (volatile uint32_t *)(uintptr_t)WIFI_MAC_INT_ENA_REG;
    volatile uint32_t *const int_clr = (volatile uint32_t *)(uintptr_t)WIFI_MAC_INT_CLR_REG;
    volatile uint32_t *const reg_33d14 = (volatile uint32_t *)(uintptr_t)0x60033d14u;

    hal_set_rx_active_pti(0);
    hal_set_rx_ack_pti(0);
    hal_set_wifi_default_pti(0);

    *reg_332b8 |= 1u;
    *int_ena &= 0xe657861fu;
    *int_ena = 0u;
    *int_clr = UINT32_MAX;
    *reg_33d14 |= 2u;

    while ((*reg_33d14 & 1u) == 0u) {
    }
}
