/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"

void hal_set_wifi_default_pti(uint32_t pti)
{
    volatile uint32_t *const reg =
        &WIFI_MAC_REG32(WIFI_MAC_COEX_RX_BEACON_PTI_REG);
    uint32_t value = *reg;
    *reg = (value & 0xfffff0ffu) | ((pti << 8) & 0x00000f00u);
}
