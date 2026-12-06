/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"
#include "pp/wdev.h"

void mac_rxbuf_init(void)
{
    volatile uint32_t *const reg_3c5c = (volatile uint32_t *)(uintptr_t)0x60033c5cu;
    volatile uint32_t *const reg_3c60 = (volatile uint32_t *)(uintptr_t)0x60033c60u;
    volatile uint32_t *const dscr_addr_hi = &WIFI_MAC_REG32(WIFI_MAC_RX_DSCR_ADDR_HI_REG);
    volatile uint32_t *const reg_3080 = (volatile uint32_t *)(uintptr_t)0x60033080u;
    volatile uint32_t *const rx_base = &WIFI_MAC_REG32(WIFI_MAC_RX_DSCR_BASE_REG);

    *reg_3c5c = (*reg_3c5c & 0xfff00000u) | 0x000e0000u;
    *reg_3c60 = (*reg_3c60 & 0xfff00000u) | 0x00080000u;
    *dscr_addr_hi = (*dscr_addr_hi & ~WIFI_MAC_RX_DSCR_ADDR_HI_MASK) | 0x3fc00000u;
    *reg_3080 = *reg_3080 & 0xffffff00u;
    *rx_base = (uint32_t)(uintptr_t)wDevCtrl.rx_head;
}
