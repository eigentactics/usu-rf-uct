/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

uint32_t hal_mac_is_txq_valid(uint32_t txq)
{
    uint32_t addr = WIFI_MAC_TXQ_PLCP0_REG(txq);
    uint32_t value = *(volatile uint32_t *)(uintptr_t)addr;
    return (value >> WIFI_MAC_TXQ_VALID_SHIFT) & UINT32_C(1);
}
