/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

int hal_mac_tx_is_cbw40(uint32_t index)
{
    uint32_t value = WIFI_MAC_REG32(WIFI_MAC_TXQ_PMD_REG(index));
    return (value & WIFI_MAC_TXQ_PMD_CBW40_MASK) != 0;
}
