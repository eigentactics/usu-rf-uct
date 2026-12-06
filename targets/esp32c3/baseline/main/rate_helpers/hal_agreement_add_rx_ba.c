/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

extern void wifi_log(int, int, int, const char *, ...);

static inline volatile uint32_t *rx_ba_reg(uint32_t address, uint32_t offset)
{
    return (volatile uint32_t *)(uintptr_t)(address - offset);
}

/*
 * Void in the original, but ic_add_rx_ba tail-returns its a0 (addba_response_txcb
 * passes it on). Retail leaves the BITMAP_HI register address there: the
 * `add a0, a0, a5` that forms it is the last write to a0.
 */
uint32_t hal_agreement_add_rx_ba(uint32_t index, uint32_t ifx,
                             const uint8_t *addr, uint32_t tid,
                             uint32_t ssn, uint32_t win_size)
{
    const volatile uint8_t *bytes = addr;
    uint32_t b5 = bytes[5];
    uint32_t b4 = bytes[4];
    uint32_t b3 = bytes[3];
    uint32_t b2 = bytes[2];
    uint32_t b1 = bytes[1];
    uint32_t b0 = bytes[0];

    wifi_log(5, 0x2000, 3,
             "<ba-add>idx:%d (ifx:%d, %02x:%02x:%02x:%02x:%02x:%02x), tid:%d, ssn:%d, winSize:%d",
             (unsigned)index, (unsigned)ifx,
             (unsigned)b0, (unsigned)b1, (unsigned)b2,
             (unsigned)b3, (unsigned)b4, (unsigned)b5,
             (unsigned)tid, (unsigned)ssn, (unsigned)win_size);

    const uint32_t offset = index * WIFI_MAC_RX_BA_STRIDE;

    b1 = bytes[1];
    b0 = bytes[0];
    b2 = bytes[2];
    b3 = bytes[3];
    *rx_ba_reg((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_ADDR_LO_OFF), offset) =
        b0 | (b1 << 8) | (b2 << 16) | (b3 << 24);

    b5 = bytes[5];
    b4 = bytes[4];
    *rx_ba_reg((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_ADDR_HI_OFF), offset) =
        b4 | (b5 << 8) | ((ifx << WIFI_MAC_RX_BA_IFX_SHIFT) & WIFI_MAC_RX_BA_IFX_MASK);

    *rx_ba_reg((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_SSN_OFF), offset) =
        ((win_size << WIFI_MAC_RX_BA_WINSIZE_SHIFT) & WIFI_MAC_RX_BA_WINSIZE_MASK) |
        (ssn & WIFI_MAC_RX_BA_SSN_MASK);

    volatile uint32_t *ctrl = rx_ba_reg((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_CTRL_OFF), offset);
    uint32_t value = *ctrl;
    *ctrl = value & ~WIFI_MAC_RX_BA_VALID;
    *rx_ba_reg((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_BITMAP_LO_OFF), offset) = 0;
    volatile uint32_t *bitmap_hi = rx_ba_reg((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_BITMAP_HI_OFF), offset);
    *bitmap_hi = 0;
    *ctrl = ((tid << WIFI_MAC_RX_BA_TID_SHIFT) & WIFI_MAC_RX_BA_TID_MASK) | UINT32_C(0xc0000005);
    return (uint32_t)(uintptr_t)bitmap_hi;
}
