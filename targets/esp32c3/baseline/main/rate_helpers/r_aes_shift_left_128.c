/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_aes_shift_left_128(void *input, void *output)
{
    const unsigned char *src = input;
    unsigned char *dst = output;

    for (unsigned int i = 15; i != 0; --i) {
        unsigned int prev = src[i - 1];
        unsigned int curr = src[i];
        dst[i] = (unsigned char)((curr << 1) | (prev >> 7));
    }

    dst[0] = (unsigned char)((unsigned int)src[0] << 1);
    return (uint32_t)(uintptr_t)input;
}
