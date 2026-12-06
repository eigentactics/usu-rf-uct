/*
 * Reconstructed EFR32xG21 RAIL radio startup and initial antenna state.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

extern void sli_rail_ff78d9bb4bfe772063473783474f9dc5(void);
extern void sli_rail_3654f2a9376e4bdd7e2c364177a94691(void);
extern void sli_rail_2d55024751d647dfef36f5f548d0f2cb(void);
extern uint8_t sli_rail_42ba343910883753b346a02b0f77ef3e(void);
extern void sli_rail_7c4474e9c252fd93501bbf7d6298f3d3(uint8_t mode, uint32_t flags);

void sli_rail_83b3e2e99c8f4d3fd0b62943447c7cff(void)
{
    sli_rail_ff78d9bb4bfe772063473783474f9dc5();
    REG32(0xb802007c) = 0x00f04800;
    sli_rail_3654f2a9376e4bdd7e2c364177a94691();
    sli_rail_2d55024751d647dfef36f5f548d0f2cb();
    REG32(0xb80150e0) = 3;
    REG32(0xb802107c) = 1;
    REG32(0xb8021014) = 0x380;
    REG32(0xb802107c) = 0x200;
    uint8_t mode = sli_rail_42ba343910883753b346a02b0f77ef3e();
    sli_rail_7c4474e9c252fd93501bbf7d6298f3d3(mode, 0);
}
