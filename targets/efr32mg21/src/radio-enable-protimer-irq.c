/*
 * Reconstructed EFR32xG21 RAIL PROTIMER interrupt initialization.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

void sli_rail_2867cf1f7327fd002fccf5d8ded311be(void)
{
    REG32(0xe000e284) = 16;
    REG32(0xe000e104) = 16;
    REG32(0xb801c00c) = 1;
}
