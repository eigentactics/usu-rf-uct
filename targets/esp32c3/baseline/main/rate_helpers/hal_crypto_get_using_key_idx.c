/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

uint32_t hal_crypto_get_using_key_idx(void)
{
    /* Retail reads the second parameter word of key entry 1. */
    return WIFI_MAC_REG32(WIFI_MAC_CRYPTO_KEY_ENTRY_REG(1) + WIFI_MAC_CRYPTO_KEY_WORD1_OFF) >> 30;
}
