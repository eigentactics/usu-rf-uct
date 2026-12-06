/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"

void hal_set_rx_beacon_pti(uint32_t pti, uint32_t control)
{
    volatile uint32_t *const reg94 =
        &WIFI_MAC_REG32(WIFI_MAC_COEX_RX_BEACON_PTI_REG);
    volatile uint32_t *const reg90 =
        &WIFI_MAC_REG32(WIFI_MAC_COEX_RX_BEACON_CTRL_REG);
    uint32_t value;

    value = *reg94;
    *reg94 = (value & 0xffff0fffu) | ((pti << 12) & 0x0000f000u);

    value = *reg90;
    *reg90 = (value & 0xfffffff0u) | (control & 0x0000000fu);
}
