/*
 * Reconstructed EFR32xG21 RAIL RAC sequencer scratch request clear.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

void sli_rail_d8be8114d0438e8c4744d07fb3afceb2(void)
{
    REG32(0xb802207c) = 0x40;
}
