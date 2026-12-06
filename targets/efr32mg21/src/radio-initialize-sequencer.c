/*
 * Reconstructed EFR32xG21 RAIL radio sequencer startup.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

extern void (*sli_rail_eae43a5e7c10721ef6e359e3bdea833c)(void);

void sli_rail_0a958662e0f9b48ba3742030a3e4e70c(void)
{
    REG32(0xb8020070) = 0;
    REG32(0xb8020074) = 0;
    REG32(0xb8020078) = 0;
    REG32(0xb800402c) = 0x200;
    REG32(0xb8021014) = 1;
    while (REG32(0xb802000c) & 0x0f000000u) {
    }
    REG32(0xb8020064) = 0xb0000000;
    REG32(0xb8020068) = 1;
    REG32(0xb802004c) = 0xb0001f88;
    sli_rail_eae43a5e7c10721ef6e359e3bdea833c();
    REG32(0xb8022014) = 1;
}
