/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

uint32_t hal_mac_rx_get_last_dscr(void)
{
    uint32_t first = WIFI_MAC_REG32(WIFI_MAC_RX_DSCR_LAST_REG);
    uint32_t second = WIFI_MAC_REG32(WIFI_MAC_RX_DSCR_ADDR_HI_REG);
    return first | (second & WIFI_MAC_RX_DSCR_ADDR_HI_MASK);
}
