/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_agc_gain_max(uint32_t);

static void __attribute__((used, noinline))
bt_bb_set_max_gain_from_reg(void)
{
    uint32_t reg = *(volatile uint32_t *)(uintptr_t)0x6001c0a4u;
    bt_agc_gain_max((reg >> 15) & 0x7fu);
}

/* The nonzero path consumes the incoming a1 despite the one-argument prototype. */
void __attribute__((naked))
bt_bb_set_max_gain(uint32_t mode __attribute__((unused)))
{
    __asm__(
        "beqz a0, 1f\n\t"
        "mv a0, a1\n\t"
        "tail bt_agc_gain_max\n\t"
        "1:\n\t"
        "tail bt_bb_set_max_gain_from_reg\n\t"
    );
}
