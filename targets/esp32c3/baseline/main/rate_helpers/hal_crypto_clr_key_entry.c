/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/hal_mac.h"

void hal_crypto_clr_key_entry(uint32_t index)
{
    volatile uint32_t *const control =
        &WIFI_MAC_REG32(WIFI_MAC_CRYPTO_KEY_VALID_REG);
    uint32_t value = *control;
    *control = value & ~(UINT32_C(1) << (index & UINT32_C(31)));

    uint32_t base = WIFI_MAC_CRYPTO_KEY_ENTRY_REG(index);
    for (uint32_t offset = 0; offset < WIFI_MAC_CRYPTO_KEY_ENTRY_SIZE; offset += UINT32_C(4)) {
        *(volatile uint32_t *)(uintptr_t)(base + offset) = 0;
    }
}
