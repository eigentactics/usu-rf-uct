/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"

void hal_clear_rx_beacon_pti(void)
{
    volatile uint32_t *reg = &WIFI_MAC_REG32(WIFI_MAC_COEX_RX_BEACON_CLEAR_REG);
    uint32_t value = *reg;
    *reg = value | 1u;
}
