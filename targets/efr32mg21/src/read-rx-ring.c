/*
 * Reconstructed EFR32xG21 RAIL buffer controller RX ring reader.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "rx-fifo.h"

extern void *fifo_memcpy(void *destination, const void *source, size_t count) __asm__("memcpy");

void sli_rail_33d661e401ffa5b40584048fe4dff1c2(uintptr_t fifo, uint8_t *destination,
                                                 uint32_t length, uint32_t offset, uint8_t consume)
{
    uint32_t capacity = 64u << (RX_WORD(fifo, 0) & 7u);
    uint32_t mask = capacity - 1u;
    if (destination) {
        uintptr_t start = RX_WORD(fifo, 4) | UINT32_C(0x20000000);
        uint32_t index = offset & mask;
        uint32_t until_wrap = capacity - index;
        if (length > until_wrap) {
            uint8_t *first = fifo_memcpy(destination, (const void *)(start + index), until_wrap);
            fifo_memcpy(first + until_wrap, (const void *)start, length - until_wrap);
        } else {
            fifo_memcpy(destination, (const void *)(start + index), length);
        }
    }
    if (consume) {
        RX_WORD(fifo, 12) = (offset + length) & (capacity | mask);
    }
}
