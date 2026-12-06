/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The disassembly does not include the four table words. The link must
   expose arch_main.o's original .LANCHOR1 table under this symbol. */
extern const volatile uint32_t lpclk_src_table[4] __asm__("w59_arch_main_LANCHOR1");

uint32_t btdm_lpclk_select_src(uint32_t src)
{
    if (src > 3u)
        return 0u;

    uint32_t mask = lpclk_src_table[src];
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x600c0024);

    uint32_t old = *reg;
    *reg = (old & UINT32_C(0x00fff000)) | mask;

    uint32_t readback = *reg;
    return (readback & mask) != 0u;
}
