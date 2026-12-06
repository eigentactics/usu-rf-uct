/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

int hal_mac_tx_set_cca(uint32_t cca)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)WIFI_MAC_TX_CCA_REG;
    uint32_t value = *reg;
    *reg = (value & ~WIFI_MAC_TX_CCA_MASK) |
           (cca << WIFI_MAC_TX_CCA_SHIFT);
    return 0;
}
