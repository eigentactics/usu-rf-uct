/*
 * Reconstructed EFR32xG21 RAIL extended radio counter read.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define PROTIMER_COUNT (*(const volatile uint32_t *)UINT32_C(0xb801c020))
#define PROTIMER_FLAGS (*(const volatile uint32_t *)UINT32_C(0xb801c064))

extern const volatile unsigned char sli_rail_b1a34801bf30cc1514fb2857dcf77060[];
extern uint32_t CORE_EnterAtomic(void);
extern void CORE_ExitAtomic(uint32_t state);

uint64_t sli_rail_c51be8ee5a1368e218ec48a993030c0a(void)
{
    uint32_t state = CORE_EnterAtomic();
    uint32_t ticks = PROTIMER_COUNT;
    uint32_t high = sli_rail_b1a34801bf30cc1514fb2857dcf77060[20];
    if (PROTIMER_FLAGS & (1u << 2)) {
        ticks = PROTIMER_COUNT;
        ++high;
    }
    CORE_ExitAtomic(state);
    return (uint64_t)(high & 3) << 32 | ticks;
}
