/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

void hal_mac_txq_disable(uint32_t queue)
{
    uint32_t address = WIFI_MAC_TXQ_PLCP0_REG(queue);
    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)address;
    uint32_t value = *reg;
    *reg = value & ~(WIFI_MAC_TXQ_ENABLE | WIFI_MAC_TXQ_VALID);
}
