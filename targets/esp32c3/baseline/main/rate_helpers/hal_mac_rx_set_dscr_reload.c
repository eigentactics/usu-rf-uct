/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

void hal_mac_rx_set_dscr_reload(void)
{
    uint32_t value = WIFI_MAC_REG32(WIFI_MAC_RX_CTRL_REG);
    WIFI_MAC_REG32(WIFI_MAC_RX_CTRL_REG) = value | WIFI_MAC_RX_CTRL_DSCR_RELOAD;
}
