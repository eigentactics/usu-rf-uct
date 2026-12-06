/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_byte_addr_inc(uint32_t addr, uint32_t byte_addr)
{
    volatile uint32_t *byte_index = (volatile uint32_t *)(uintptr_t)byte_addr;
    uint32_t next = *byte_index + 1u;

    if (next == 4u) {
        volatile uint32_t *word_index = (volatile uint32_t *)(uintptr_t)addr;
        *byte_index = 0u;
        *word_index = *word_index + 1u;
    } else {
        *byte_index = next;
    }

    return addr;
}
