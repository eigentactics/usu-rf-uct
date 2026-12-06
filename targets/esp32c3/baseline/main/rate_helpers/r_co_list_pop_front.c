/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t list_word_t __attribute__((__may_alias__));

uint32_t r_co_list_pop_front(void *list)
{
    list_word_t *words = list;
    uint32_t head = words[0];

    if (head != 0) {
        uint32_t next = *(const list_word_t *)(uintptr_t)head;
        words[0] = next;
        if (next == 0)
            words[1] = 0;
    }

    return head;
}
