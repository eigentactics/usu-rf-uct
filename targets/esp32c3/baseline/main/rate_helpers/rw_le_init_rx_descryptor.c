/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_init_rx_descryptor(uint32_t descriptor, uint32_t word0_low,
                                 uint32_t word2_low, uint32_t word2_high)
{
    volatile uint32_t *const words = (volatile uint32_t *)(uintptr_t)descriptor;
    uint32_t value;

    words[0] = 0;
    words[1] = 0;
    words[2] = 0;

    value = words[0];
    words[0] = (value & UINT32_C(0xffff8000)) |
               (word0_low & UINT32_C(0x7fff));

    value = words[2];
    words[2] = (value & UINT32_C(0xffff0000)) |
               (word2_low & UINT32_C(0xffff));

    value = words[2];
    words[2] = (value & UINT32_C(0xffff)) | (word2_high << 16);

    return descriptor;
}
