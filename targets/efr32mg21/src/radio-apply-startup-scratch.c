/*
 * Reconstructed EFR32xG21 RAIL conditional radio startup scratch update.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

void sli_rail_1161b5fbd248b16b9006cacb961f2bf2(const uint8_t *handle, uint32_t flags)
{
    const uint32_t scratch = REG32(0xb8020070);
    if (!(flags & 0x80u) && !(scratch & 0x400000u)) {
        REG32(0xb8016020) = 0x200000;
        if (handle[30]) {
            REG32(0xb8015100) = 1;
        }
    }
}
