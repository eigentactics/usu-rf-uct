/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

void hal_crypto_disable(uint32_t selector, uint32_t mask)
{
    if (selector == 0u) {
        WIFI_MAC_REG32(WIFI_MAC_CRYPTO_CTRL_REG(0)) = 0x00030000u;
    } else if (selector == 1u) {
        WIFI_MAC_REG32(WIFI_MAC_CRYPTO_CTRL_REG(1)) = 0x00030000u;
    }

    volatile uint32_t *reg = &WIFI_MAC_REG32(WIFI_MAC_CRYPTO_KEY_VALID_REG);
    uint32_t value = *reg;
    *reg = value & ~mask;
}
