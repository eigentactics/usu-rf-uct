/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"
#include "pp/wdev.h"

/*
 * Hardware RX DMA valid SRAM address bounds (0x60033c60 low, 0x60033c5c high):
 *   ESP32-C3 (400 KiB SRAM): 0x3fc80000 .. 0x3fce0000
 *   ESP32-S3 (512 KiB SRAM): 0x3fc84000 .. 0x3fcf8000
 */
#if defined(__XTENSA__)
#define MAC_RXBUF_SRAM_HI_OFFSET 0x000f8000u
#define MAC_RXBUF_SRAM_LO_OFFSET 0x00084000u
#else
#define MAC_RXBUF_SRAM_HI_OFFSET 0x000e0000u
#define MAC_RXBUF_SRAM_LO_OFFSET 0x00080000u
#endif

void mac_rxbuf_init(void)
{
    volatile uint32_t *const reg_3c5c = (volatile uint32_t *)(uintptr_t)0x60033c5cu;
    volatile uint32_t *const reg_3c60 = (volatile uint32_t *)(uintptr_t)0x60033c60u;
    volatile uint32_t *const dscr_addr_hi = &WIFI_MAC_REG32(WIFI_MAC_RX_DSCR_ADDR_HI_REG);
    volatile uint32_t *const reg_3080 = (volatile uint32_t *)(uintptr_t)0x60033080u;
    volatile uint32_t *const rx_base = &WIFI_MAC_REG32(WIFI_MAC_RX_DSCR_BASE_REG);

    *reg_3c5c = (*reg_3c5c & 0xfff00000u) | MAC_RXBUF_SRAM_HI_OFFSET;
    *reg_3c60 = (*reg_3c60 & 0xfff00000u) | MAC_RXBUF_SRAM_LO_OFFSET;
    *dscr_addr_hi = (*dscr_addr_hi & ~WIFI_MAC_RX_DSCR_ADDR_HI_MASK) | 0x3fc00000u;
    *reg_3080 = *reg_3080 & 0xffffff00u;
    *rx_base = (uint32_t)(uintptr_t)wDevCtrl.rx_head;
}
