/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mf_cache_list[];

/* The original tail call forwards the value left in RV32 register a0. */
extern uint32_t heap_caps_free(void *ptr);

typedef uint32_t word_t __attribute__((__may_alias__));

uint32_t update_mcast_filter_cache_list(uint32_t entry_addr)
{
    word_t *head = (word_t *)(void *)s_mf_cache_list;

    if (*head == 0)
        return entry_addr;

    word_t *entry = (word_t *)(uintptr_t)entry_addr;
    uint32_t prev = entry[1];
    uint32_t next = entry[0];

    if (prev == 0)
        *head = next;
    else
        ((word_t *)(uintptr_t)prev)[0] = next;

    if (next != 0)
        ((word_t *)(uintptr_t)next)[1] = prev;

    return heap_caps_free(entry);
}
