/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

void hal_mac_set_bssid(uint32_t index, const uint8_t *bssid)
{
    const volatile uint8_t *bytes = bssid;
    uint32_t offset = index << 3;
    volatile uint32_t *bssid_lo = &WIFI_MAC_REG32(WIFI_MAC_BSSID_LO_REG(0) + offset);
    volatile uint32_t *bssid_hi = &WIFI_MAC_REG32(WIFI_MAC_BSSID_HI_REG(0) + offset);
    volatile uint32_t *mask_lo = &WIFI_MAC_REG32(WIFI_MAC_BSSID_MASK_LO_REG(0) + offset);
    volatile uint32_t *mask_hi = &WIFI_MAC_REG32(WIFI_MAC_BSSID_MASK_HI_REG(0) + offset);

    uint32_t b1 = bytes[1];
    uint32_t b0 = bytes[0];
    uint32_t b3 = bytes[3];
    uint32_t b2 = bytes[2];
    uint32_t low = b0 | (b1 << 8) | (b2 << 16) | (b3 << 24);

    uint32_t value = *mask_hi;
    *mask_hi = value & ~WIFI_MAC_BSSID_ENABLE;
    *bssid_lo = low;

    value = *bssid_hi;
    uint32_t b5 = bytes[5];
    uint32_t b4 = bytes[4];
    *bssid_hi = (value & 0xffff0000u) | (b5 << 8) | b4;

    *mask_lo = 0xffffffffu;
    *mask_hi = 0x0000ffffu;
    value = *mask_hi;
    *mask_hi = value | WIFI_MAC_BSSID_ENABLE;
}
