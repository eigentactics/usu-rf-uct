/*
 * Reconstructed EFR32xG21 RAIL radio block clock startup.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

void sli_rail_ff78d9bb4bfe772063473783474f9dc5(void)
{
    REG32(0x50008280) = 1;
    REG32(0x5000c028) &= ~2u;
    REG32(0xb800d004) = 1;
    REG32(0x54005004) = 1;
    REG32(0xb8015004) = 1;
    REG32(0xb8011004) = 1;
    REG32(0xb8005004) = 1;
    REG32(0xb801d004) = 1;
    REG32(0xb8021004) = 1;
    REG32(0xb8019004) = 1;
}
