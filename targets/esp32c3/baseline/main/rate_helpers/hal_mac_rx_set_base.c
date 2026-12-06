/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

void hal_mac_rx_set_base(uint32_t base)
{
    WIFI_MAC_REG32(WIFI_MAC_RX_DSCR_BASE_REG) = base;
}
