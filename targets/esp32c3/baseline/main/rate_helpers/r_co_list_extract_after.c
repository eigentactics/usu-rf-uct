/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

typedef uint32_t list_word_t __attribute__((__may_alias__));
typedef uint32_t (*list_assert_fn)(uint32_t, const char *, uint32_t);

static uint32_t list_assert(uint32_t line)
{
    return ((list_assert_fn)r_plf_funcs_p[2])(0, "co_list.c", line);
}

uint32_t r_co_list_extract_after(void *list, uint32_t prev, uint32_t node)
{
    volatile list_word_t *ends = (volatile list_word_t *)list;
    uint32_t result = (uint32_t)(uintptr_t)list;

    if (list == 0)
        result = list_assert(271);
    if (node == 0)
        result = list_assert(272);

    if (prev == 0) {
        if (ends[0] != node)
            result = list_assert(277);

        uint32_t head = ends[0];
        ends[0] = *(volatile list_word_t *)(uintptr_t)head;
    } else {
        volatile list_word_t *prev_next =
            (volatile list_word_t *)(uintptr_t)prev;

        if (*prev_next != node)
            result = list_assert(284);

        *prev_next = *(volatile list_word_t *)(uintptr_t)node;
    }

    if (ends[1] == node)
        ends[1] = prev;

    return result;
}
