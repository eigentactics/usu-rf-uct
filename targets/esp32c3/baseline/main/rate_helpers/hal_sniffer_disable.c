/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"

void hal_sniffer_disable(void)
{
    volatile uint32_t *const reg = &WIFI_MAC_REG32(WIFI_MAC_SNIFFER_FILTER_REG);

    *reg &= ~UINT32_C(0x8000);
    *reg |=  UINT32_C(0x0001);
    *reg |=  UINT32_C(0x0002);
    *reg |=  UINT32_C(0x0004);
    *reg |=  UINT32_C(0x0008);
    *reg &= ~UINT32_C(0x0020);
    *reg &= ~UINT32_C(0x0040);
    *reg &= ~UINT32_C(0x0080);
}
