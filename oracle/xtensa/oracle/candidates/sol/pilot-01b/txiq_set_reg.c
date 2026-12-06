/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t txiq_set_reg(uint32_t value, uint32_t selector)
{
    volatile uint32_t *const txiq = (volatile uint32_t *)(uintptr_t)0x6000607cu;
    int use_low_field = (selector & 0xffu) != 0;
    int limit = use_low_field ? 15 : 31;
    int sample = (int)(value & 0xffu);
    if (sample >= 128)
        sample -= 256;

    if (sample > limit)
        sample = limit;
    if (sample < -limit)
        sample = -limit;

    uint32_t encoded = (uint8_t)sample;
    if (use_low_field)
        *txiq = (*txiq & ~0x1fu) | (encoded & 0x1fu);
    else
        *txiq = (*txiq & ~0x7e0u) | ((encoded & 0x3fu) << 5);

    return encoded;
}
