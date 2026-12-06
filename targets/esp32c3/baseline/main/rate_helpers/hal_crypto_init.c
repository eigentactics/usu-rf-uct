/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

void hal_crypto_init(void)
{
    WIFI_MAC_REG32(WIFI_MAC_CRYPTO_CTRL_REG(0)) = 0x00030000u;
    WIFI_MAC_REG32(WIFI_MAC_CRYPTO_CTRL_REG(1)) = 0x00030000u;
    WIFI_MAC_REG32(0x60033808u) = 0u;
    WIFI_MAC_REG32(0x6003380cu) = 0u;
    WIFI_MAC_REG32(WIFI_MAC_CRYPTO_CFG_REG) = 0u;

    volatile uint32_t *const reg = &WIFI_MAC_REG32(0x60033840u);
    uint32_t value = *reg;
    *reg = value | 0x19u;
}
