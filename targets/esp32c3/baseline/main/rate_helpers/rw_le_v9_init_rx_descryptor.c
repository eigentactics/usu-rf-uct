/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_v9_init_rx_descryptor(uint32_t base, uint32_t field,
                                    uint32_t word16_hi, uint32_t word12_hi)
{
    volatile uint32_t *const desc = (volatile uint32_t *)(uintptr_t)base;
    uint32_t word;

    desc[0] = 0;
    desc[1] = 0;
    desc[2] = 0;

    word = desc[0];
    desc[0] = (word & UINT32_C(0xffff8000)) | (field & UINT32_C(0x7fff));

    word = desc[4];
    desc[4] = (word & UINT32_C(0xffff)) | (word16_hi << 16);

    word = desc[3];
    desc[3] = (word & UINT32_C(0xffff)) | (word12_hi << 16);

    return base;
}
