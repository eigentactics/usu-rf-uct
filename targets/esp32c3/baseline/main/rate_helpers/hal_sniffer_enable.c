/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/mac_regs.h"

void hal_sniffer_enable(void)
{
    volatile uint32_t *const reg = &WIFI_MAC_REG32(WIFI_MAC_SNIFFER_FILTER_REG);

    *reg |= UINT32_C(0x8000);
    *reg &= ~UINT32_C(0x01);
    *reg &= ~UINT32_C(0x02);
    *reg &= ~UINT32_C(0x04);
    *reg &= ~UINT32_C(0x08);
    *reg |= UINT32_C(0x20);
    *reg |= UINT32_C(0x40);
    *reg |= UINT32_C(0x80);
}
