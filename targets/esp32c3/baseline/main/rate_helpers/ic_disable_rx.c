/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

void ic_disable_rx(void)
{
    volatile uint32_t *const reg = &WIFI_MAC_REG32(WIFI_MAC_RX_CTRL_REG);
    uint32_t value = *reg;
    *reg = value & ~WIFI_MAC_RX_CTRL_ENABLE;
}
