/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static int32_t signed_word(uint32_t word)
{
    if (word <= INT32_MAX)
        return (int32_t)word;
    return -1 - (int32_t)(UINT32_MAX - word);
}

uint32_t rfpll_set_freq(uint32_t freq, uint32_t selector,
                        uint32_t offset, uint32_t out_addr)
{
    static const uint8_t ref_values[] = {26, 32, 48};
    uint32_t index = (uint8_t)(selector - 1u);
    uint32_t ref = index < 3u ? ref_values[index] : 40u;
    uint32_t divisor = ref * 3000u;
    uint32_t acc = ((freq * 1000u + offset) << 2) - (divisor << 5);
    volatile uint8_t *out = (volatile uint8_t *)(uintptr_t)out_addr;

    uint8_t digit = (uint8_t)(signed_word(acc) / (int32_t)divisor);
    out[0] = digit;
    acc = (acc - (uint32_t)digit * divisor) << 8;

    digit = (uint8_t)(signed_word(acc) / (int32_t)divisor);
    out[1] = digit;
    acc = (acc - (uint32_t)digit * divisor) << 8;

    out[2] = (uint8_t)(signed_word(acc) / (int32_t)divisor);
    return freq;
}
