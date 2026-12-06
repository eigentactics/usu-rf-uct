/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

extern void wifi_log(int, int, int, const char *, ...);

/*
 * Void in the original, but ic_reset_rx_ba tail-returns its a0. Retail leaves
 * the BITMAP_HI register address there (`add a0, a0, a5` is the last write).
 */
uint32_t hal_agreement_clr_rx_ba(uint32_t entry, uint32_t tid,
                             uint32_t ssn, uint32_t win_size)
{
    wifi_log(5, 0x2000, 3, "<ba-clr>idx:%d, tid:%d, ssn:%d, winSize:%d",
             entry, tid, ssn, win_size);

    const uint32_t offset = WIFI_MAC_RX_BA_STRIDE * entry;
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_CTRL_OFF) - offset);
    volatile uint32_t *const ssn_reg =
        (volatile uint32_t *)(uintptr_t)((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_SSN_OFF) - offset);
    volatile uint32_t *const bitmap_lo =
        (volatile uint32_t *)(uintptr_t)((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_BITMAP_LO_OFF) - offset);
    volatile uint32_t *const bitmap_hi =
        (volatile uint32_t *)(uintptr_t)((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_BITMAP_HI_OFF) - offset);

    *control = 0;
    *ssn_reg = ((win_size << WIFI_MAC_RX_BA_WINSIZE_SHIFT) & WIFI_MAC_RX_BA_WINSIZE_MASK) |
               (ssn & WIFI_MAC_RX_BA_SSN_MASK);
    *bitmap_lo = 0;
    *bitmap_hi = 0;
    *control = UINT32_C(0xc0000005) | ((tid << WIFI_MAC_RX_BA_TID_SHIFT) & WIFI_MAC_RX_BA_TID_MASK);
    return (uint32_t)(uintptr_t)bitmap_hi;
}
