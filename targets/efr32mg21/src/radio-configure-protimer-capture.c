/*
 * Reconstructed EFR32xG21 RAIL PROTIMER capture channel setup.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

void sli_rail_6fba69fb8464276fb40686c982612f36(uint32_t channel, uint32_t source)
{
    REG32(0xb801c000u + ((channel + 16u) << 4)) = (source & 0x01e00000u) | 3u;
}
