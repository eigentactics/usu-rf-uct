/*
 * Reconstructed EFR32xG21 RAIL RAC sequencer scratch request.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

void sli_rail_f9e5228e0d9c01913b590cb22fe86427(void)
{
    REG32(0xb802107c) = 1;
}
