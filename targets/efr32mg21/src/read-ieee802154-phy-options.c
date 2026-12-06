/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 PHY option getter.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

uint32_t sli_rail_788b3657c509a8fc304f09cc58d808a3(void *handle)
{
    (void)handle;
    return REG32(0xb0001f40u);
}
