/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 PHY option setter.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

uint32_t sli_rail_afeea334a0413e3fba4d9024b9c8696e(void *handle, uint32_t options)
{
    (void)handle;
    REG32(0xb0001f40u) = options;
    return 0;
}
