/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

extern void wdev_bank_store(uint32_t, uint32_t, uint32_t);

void wdev_mac_reg_store(void *buffer)
{
    const uint32_t base = (uint32_t)(uintptr_t)buffer;

    wdev_bank_store(base, WDEV_MAC_BANK0_REG, WDEV_MAC_BANK0_WORDS);
    wdev_bank_store(base + WDEV_MAC_BANK1_OFF, WDEV_MAC_BANK1_REG, WDEV_MAC_BANK1_WORDS);
    wdev_bank_store(base + WDEV_MAC_BANK2_OFF, WDEV_MAC_BANK2_REG, WDEV_MAC_BANK2_WORDS);
    wdev_bank_store(base + WDEV_MAC_BANK3_OFF, WDEV_MAC_BANK3_REG, WDEV_MAC_BANK3_WORDS);
    wdev_bank_store(base + WDEV_MAC_BANK4_OFF, WDEV_MAC_BANK4_REG, WDEV_MAC_BANK4_WORDS);
    wdev_bank_store(base + WDEV_MAC_BANK5_OFF, WDEV_MAC_BANK5_REG, WDEV_MAC_BANK5_WORDS);
}
