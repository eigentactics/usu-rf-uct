/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"

void hal_set_rx_beacon_time(uint32_t arg0, uint32_t arg1)
{
    volatile uint32_t *const reg80 =
        &WIFI_MAC_REG32(WIFI_MAC_COEX_RX_BEACON_TIME_REG);
    volatile uint32_t *const reg8c =
        &WIFI_MAC_REG32(WIFI_MAC_COEX_RX_BEACON_TIME_HI_REG);

    uint32_t value = *reg80;
    *reg80 = (value & 0xffff0000u) | (arg0 & 0xffffu);

    value = *reg8c;
    *reg8c = (value & 0xffffff00u) | ((arg1 >> 8) & 0xffu);
}
