/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

extern void wifi_log(int, int, int, const char *, ...);

void hal_agreement_del_rx_ba(uint32_t index)
{
    const uint32_t offset = index * WIFI_MAC_RX_BA_STRIDE;
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_CTRL_OFF) - offset);
    volatile uint32_t *const bitmap_lo =
        (volatile uint32_t *)(uintptr_t)((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_BITMAP_LO_OFF) - offset);
    volatile uint32_t *const bitmap_hi =
        (volatile uint32_t *)(uintptr_t)((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_BITMAP_HI_OFF) - offset);

    uint32_t value = *control;
    wifi_log(5, 0x2000, 3, "<ba-del>idx:%d, tid:%d",
             (unsigned int)index, (unsigned int)((value >> 12) & 0xfu));

    value = *control;
    *control = value & ~WIFI_MAC_RX_BA_VALID;
    *bitmap_lo = 0;
    *bitmap_hi = 0;
    value = *control;
    *control = value | WIFI_MAC_RX_BA_VALID;
    *control = 0;
}
