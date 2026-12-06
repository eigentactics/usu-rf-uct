/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

extern void hal_crypto_clr_key_entry(uint8_t, uint8_t);

void wDev_remove_KeyEntry(uint8_t entry, uint8_t selector)
{
    /* RV32 register shifts use only the low five bits of the count. */
    const uint32_t mask = ~(UINT32_C(1) << (entry & 31u));
    volatile uint32_t *const keys = wDevCtrl.key_entry_mask;

    /* Retail leaves key_entry_mask[2] alone. */
    keys[0] &= mask;
    keys[1] &= mask;
    keys[3] &= mask;

    hal_crypto_clr_key_entry(entry, selector);
}
