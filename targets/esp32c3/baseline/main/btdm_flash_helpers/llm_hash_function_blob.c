/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

uint32_t llm_hash_function_blob(const void *blob, size_t length)
{
    const unsigned char *p = blob;
    uint8_t state[4] = {0};

    while (length != 0) {
        for (unsigned int i = 3; i != 0; --i) {
            uint32_t current = state[i];
            uint32_t lower = state[i - 1];
            state[i] = (uint8_t)(current + ((current << 7) | (lower >> 1)));
        }

        uint32_t low = state[0];
        state[0] = (uint8_t)(low - (low << 7) + *p);
        ++p;
        --length;
    }

    return (uint32_t)state[0]
         | ((uint32_t)state[1] << 8)
         | ((uint32_t)state[2] << 16)
         | ((uint32_t)state[3] << 24);
}
