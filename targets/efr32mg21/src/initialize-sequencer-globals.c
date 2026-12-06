/*
 * Reconstructed EFR32xG21 RAIL radio sequencer global initialization.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#include <stddef.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

extern volatile uint8_t sli_rail_4f035f7b636407302a73e486ed07742f;
extern void sli_rail_2079853137a39b9d404b4228d973f1ee(void);
extern void *rail_hal_memset(void *, int, size_t) __asm__("memset");

void sli_rail_9743c96ef075be688881e5d1e5667476(void)
{
    volatile uint32_t *const profile = (volatile uint32_t *)UINT32_C(0xb0001fc4);
    uint32_t saved[7];
    for (size_t i = 0; i < 7; ++i) {
        saved[i] = profile[i];
    }
    rail_hal_memset((void *)UINT32_C(0xb0001ea0), 0, 140);
    rail_hal_memset((void *)UINT32_C(0xb0001f2c), 0, 212);
    REG32(0xb0001f34u) = UINT32_C(0x11111110);
    sli_rail_2079853137a39b9d404b4228d973f1ee();
    if (sli_rail_4f035f7b636407302a73e486ed07742f) {
        for (size_t i = 0; i < 7; ++i) {
            profile[i] = saved[i];
        }
    }
}
