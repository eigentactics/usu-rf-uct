/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static inline void store_word(uint32_t address, uint32_t value)
{
    *(volatile uint32_t *)(uintptr_t)address = value;
}

uint32_t r_co_list_pool_init(void *list, void *pool,
                             uint32_t stride, uint32_t count)
{
    uint32_t list_addr = (uint32_t)(uintptr_t)list;
    uint32_t base = (uint32_t)(uintptr_t)pool;
    uint32_t current = base;
    uint32_t last_index = count - 1u;

    store_word(list_addr, base);

    for (uint32_t i = 0; i < last_index; ++i) {
        uint32_t next = current + stride;
        store_word(current, next);
        current = next;
    }

    uint32_t tail = base + last_index * stride;
    store_word(tail, 0u);
    store_word(list_addr + 4u, tail);

    return list_addr;
}
