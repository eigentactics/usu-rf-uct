/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void wapi_put_be32(uint8_t *cursor, uint32_t value)
{
    uint32_t dst;
    uint32_t tmp;

    /* cursor addresses a 32-bit pointer slot. Reload it after the byte stores. */
    __asm__ volatile (
        "lw   %[dst], 0(%[cursor])\n\t"
        "li   %[tmp], 20\n\t"
        "sb   %[tmp], 1(%[dst])\n\t"
        "li   %[tmp], 114\n\t"
        "sb   zero, 0(%[dst])\n\t"
        "sb   %[tmp], 2(%[dst])\n\t"
        "sb   %[value], 3(%[dst])\n\t"
        "lw   %[dst], 0(%[cursor])\n\t"
        "addi %[dst], %[dst], 4\n\t"
        "sw   %[dst], 0(%[cursor])"
        : [dst] "=&r" (dst), [tmp] "=&r" (tmp)
        : [cursor] "r" (cursor), [value] "r" (value)
        : "memory"
    );
}
