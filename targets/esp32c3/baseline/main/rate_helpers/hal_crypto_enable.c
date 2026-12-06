/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

void hal_crypto_enable(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3)
{
    volatile uint32_t *const control = (volatile uint32_t *)(uintptr_t)
        (a0 == 1u ? WIFI_MAC_CRYPTO_CTRL_REG(1) : WIFI_MAC_CRYPTO_CTRL_REG(0));
    volatile uint32_t *const config =
        &WIFI_MAC_REG32(WIFI_MAC_CRYPTO_CFG_REG);
    uint32_t value;

    (void)a2;

    value = (a1 & 0xfbu) == 1u ? 0x10030103u : 0x00030103u;
    if (a3 != 0u)
        value |= 0x00000200u;
    *control = value;

    if (a1 == 4u) {
        value = *config;
        *config = value | 0x003fffc0u;
        value = *control;
        *control = (value & 0x3fffffffu) | 0x80000000u;
    } else {
        value = *config;
        *config = value & 0xffc0003fu;
        value = *control;
        *control = value & 0x3fffffffu;
    }
}
