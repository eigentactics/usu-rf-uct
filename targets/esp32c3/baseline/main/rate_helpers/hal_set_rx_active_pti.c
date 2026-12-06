/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"

void hal_set_rx_active_pti(uint32_t pti)
{
    volatile uint32_t *const reg = &WIFI_MAC_REG32(WIFI_MAC_COEX_RX_PTI_REG);
    uint32_t value = *reg;
    *reg = (value & ~UINT32_C(0xF)) | (pti & UINT32_C(0xF));
}
