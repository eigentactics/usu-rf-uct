/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *phy_param_rom;

uint32_t rom_phy_param_addr(uint32_t addr)
{
    phy_param_rom = (void *)(uintptr_t)addr;
    return addr;
}
