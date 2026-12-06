/*
 * Reconstructed EFR32xG21 RAIL PTI auxiliary data output.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

void PTI_AuxdataOutput(uint32_t data)
{
    if (REG32(0xb802007cu) & (UINT32_C(1) << 31)) {
        REG32(0xb8004088u) = data;
    }
}
