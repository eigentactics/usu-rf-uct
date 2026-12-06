/*
 * Reconstructed EFR32xG21 RAIL synthesizer control initialization.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

void sli_rail_3654f2a9376e4bdd7e2c364177a94691(void)
{
    REG32(0xb802107cu) = UINT32_C(1) << 10;
}
