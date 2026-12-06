/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t llm_hash_function_blob(uint32_t address, uint32_t length)
{
    uint8_t state[4] = {0};
    const uint32_t end = address + length;

    while (address != end) {
        for (unsigned i = 3; i != 0; --i) {
            uint32_t current = state[i];
            uint32_t lower = state[i - 1];
            state[i] = (uint8_t)(current + ((current << 7) | (lower >> 1)));
        }

        uint32_t low = state[0];
        uint32_t input = *(const uint8_t *)(uintptr_t)address;
        state[0] = (uint8_t)(low - (low << 7) + input);
        ++address;
    }

    return (uint32_t)state[0]
         | ((uint32_t)state[1] << 8)
         | ((uint32_t)state[2] << 16)
         | ((uint32_t)state[3] << 24);
}
