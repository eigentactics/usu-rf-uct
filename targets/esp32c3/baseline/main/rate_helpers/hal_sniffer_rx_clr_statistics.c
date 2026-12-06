/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"

void hal_sniffer_rx_clr_statistics(void)
{
    volatile uint32_t *const reg = &WIFI_MAC_REG32(WIFI_MAC_SNIFFER_STATS_REG);
    const uint32_t mask = UINT32_C(0x80000000);

    uint32_t value = *reg;
    *reg = value | mask;

    value = *reg;
    *reg = value & ~mask;
}
