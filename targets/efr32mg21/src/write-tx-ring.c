/*
 * Reconstructed EFR32xG21 RAIL buffer controller TX ring writer.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "rx-fifo.h"

extern void *fifo_memcpy(void *destination, const void *source, size_t count) __asm__("memcpy");

void sli_rail_d098fb7ee08dc8d454a1df118de69bc4(uintptr_t fifo, const volatile uint8_t *source, uint32_t count)
{
    uint32_t direct = count < 4u ? count : 4u;
    for (uint32_t i = 0; i < direct; ++i) {
        RX_WORD(fifo, 24) = source[i];
    }
    if (count <= 4u) {
        return;
    }

    uint32_t length = count - 4u;
    uint32_t config = RX_WORD(fifo, 0);
    uint32_t initial = RX_WORD(fifo, 8);
    uint32_t capacity = 64u << (config & 7u);
    uint32_t mask = capacity - 1u;
    uint32_t index = initial & mask;
    uintptr_t start = RX_WORD(fifo, 4) | UINT32_C(0x20000000);
    uint32_t until_wrap = capacity - index;
    if (length <= until_wrap) {
        fifo_memcpy((void *)(start + index), (const void *)(source + 4), length);
    } else {
        fifo_memcpy((void *)(start + index), (const void *)(source + 4), until_wrap);
        fifo_memcpy((void *)start, (const void *)(source + 4 + until_wrap), length - until_wrap);
    }
    RX_WORD(fifo, 8) = (initial + length) & (capacity | mask);
}
