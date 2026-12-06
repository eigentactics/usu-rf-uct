/*
 * Reconstructed EFR32xG21 RAIL radio option mask query.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

uint32_t sli_rail_10ac1cf98a783c6bdb18657a1d32c8ed(void *handle, uint32_t mask)
{
    (void)handle;
    return (REG32(0xb0001ea0u) & mask) == mask;
}
