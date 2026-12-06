/*
 * Reconstructed EFR32xG21 RAIL buffer controller word programming.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t state);

void sli_rail_86983bfebc3fcf81f3ab3444e4625a88(uint32_t first, uint32_t second, uint32_t third)
{
    const uint32_t state = CORE_EnterCritical();
    REG32(0x54004030) = 1;
    REG32(0x54004008) = third;
    REG32(0x5400400c) = first;
    REG32(0x54004010) = second;
    REG32(0x540060e0) = 4;
    REG32(0xe000e284) = 1;
    CORE_ExitCritical(state);
    if (second) {
        REG32(0x54004030) = 2;
    }
}
