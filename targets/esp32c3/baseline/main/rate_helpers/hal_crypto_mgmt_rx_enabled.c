/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/hal_mac.h"

uint32_t hal_crypto_mgmt_rx_enabled(uint32_t index)
{
    uintptr_t address = (index == 1u) ? WIFI_MAC_CRYPTO_CTRL_REG(1) : WIFI_MAC_CRYPTO_CTRL_REG(0);
    uint32_t value = *(volatile uint32_t *)address;
    return (value >> 17) & 1u; /* WIFI_MAC_CRYPTO_CTRL_MGMT_RX */
}
