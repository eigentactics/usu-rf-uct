/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t prbs9_word __attribute__((__may_alias__));

uint32_t prbs9_gen(uint32_t address)
{
    uint32_t state = 0xffffu;

    for (uint32_t offset = 0; offset < 1028u; offset += 4u) {
        uint32_t word = 0;

        for (unsigned bit = 0; bit < 32u; ++bit) {
            uint32_t feedback = ((state >> 8) ^ (state >> 4)) & 1u;
            state = (state << 1) | feedback;
            word |= ((state >> 9) & 1u) << bit;
        }

        *(volatile prbs9_word *)(uintptr_t)(address + offset) = word;
    }

    return address + 1028u;
}
