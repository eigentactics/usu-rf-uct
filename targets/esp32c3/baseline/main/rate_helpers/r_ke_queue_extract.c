/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_ke_queue_extract(void *queue, uint32_t predicate_addr, uint32_t arg)
{
    typedef uint32_t (*predicate_fn)(uint32_t, uint32_t);

    volatile uint32_t *head = (volatile uint32_t *)queue;
    uint32_t current = *head;
    uint32_t previous = 0;

    while (current != 0) {
        predicate_fn predicate = (predicate_fn)(uintptr_t)predicate_addr;
        volatile uint32_t *link = (volatile uint32_t *)(uintptr_t)current;
        uint32_t matched = predicate(current, arg);
        uint32_t next = *link;

        if (matched != 0) {
            if (previous != 0)
                *(volatile uint32_t *)(uintptr_t)previous = next;
            else
                *head = next;

            if (*link == 0)
                head[1] = previous;
            else
                *link = 0;

            return current;
        }

        previous = current;
        current = next;
    }

    return 0;
}
