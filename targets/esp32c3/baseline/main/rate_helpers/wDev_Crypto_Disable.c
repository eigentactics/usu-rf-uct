/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

/* Preserve the original call's register arguments: index in a0, old word in a1. */
extern void hal_crypto_disable_rv32(uint32_t index, uint32_t old_word)
    __asm__("hal_crypto_disable");

void wDev_Crypto_Disable(uint8_t index)
{
    volatile uint32_t *slot = &wDevCtrl.key_entry_mask[index];
    uint32_t old_word = *slot;
    *slot = 0;
    hal_crypto_disable_rv32(index, old_word);
}
