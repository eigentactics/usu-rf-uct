/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

uint32_t hal_crypto_is_key_valid(uint32_t key)
{
    uint32_t status = WIFI_MAC_REG32(WIFI_MAC_CRYPTO_KEY_VALID_REG);
    return (status & (UINT32_C(1) << (key & 31u))) != 0u;
}
