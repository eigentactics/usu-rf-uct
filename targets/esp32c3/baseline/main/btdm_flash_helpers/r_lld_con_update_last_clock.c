/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t r_lld_read_clock(void);

/* Bind this reference to lld_con.o's original .LANCHOR1 storage.
   If the anchor is object-local, an ordinary separate-object link cannot
   resolve it; the link must expose the original anchor. */
extern uint32_t lld_con_anchor1[] __asm__("w59_lld_con_LANCHOR1");

uint32_t r_lld_con_update_last_clock(void)
{
    uint32_t clock = r_lld_read_clock();
    *(volatile uint32_t *)&lld_con_anchor1[0x50 / sizeof(uint32_t)] = clock;
    return clock;
}
