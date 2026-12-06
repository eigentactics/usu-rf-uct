/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uint64_t square_signed_word(uint32_t word)
{
    int64_t value = (int64_t)word;
    if (word & UINT32_C(0x80000000))
        value -= INT64_C(0x100000000);
    return (uint64_t)(value * value);
}

/* Retail returns the 64-bit sum >> 18 in a0:a1; phy_corr_pwr_sum adds both words. */
uint64_t phy_corr_get_pwr(void)
{
    uint32_t r0 = *(volatile const uint32_t *)(uintptr_t)0x60006148u;
    uint32_t r1 = *(volatile const uint32_t *)(uintptr_t)0x6000614cu;
    uint32_t r2 = *(volatile const uint32_t *)(uintptr_t)0x60006150u;
    uint32_t r3 = *(volatile const uint32_t *)(uintptr_t)0x60006154u;

    uint64_t sum = square_signed_word(r0 + r3)
                 + square_signed_word(r1 - r2)
                 + square_signed_word(r0 - r3)
                 + square_signed_word(r1 + r2);

    return sum >> 18;
}
