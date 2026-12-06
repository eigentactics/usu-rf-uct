/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

void hal_mac_clr_bssid(uint32_t index)
{
    volatile uint32_t *const reg = &WIFI_MAC_REG32(WIFI_MAC_BSSID_MASK_HI_REG(index));
    const uint32_t value = *reg;
    *reg = value & ~WIFI_MAC_BSSID_ENABLE;
}
