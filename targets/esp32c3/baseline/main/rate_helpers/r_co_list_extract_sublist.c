/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

typedef uint32_t list_word_t __attribute__((__may_alias__));
typedef void (*list_assert_fn)(int, const char *, int);

uint32_t r_co_list_extract_sublist(void *list, void *prev, void *last)
{
    if (list == 0)
        ((list_assert_fn)r_plf_funcs_p[2])(0, "co_list.c", 310);
    if (last == 0)
        ((list_assert_fn)r_plf_funcs_p[2])(0, "co_list.c", 311);

    list_word_t *ends = (list_word_t *)list;
    list_word_t next = *(const list_word_t *)last;

    if (prev == 0)
        ends[0] = next;
    else
        *(list_word_t *)prev = next;

    if (ends[1] == (uint32_t)(uintptr_t)last)
        ends[1] = (uint32_t)(uintptr_t)prev;

    return (uint32_t)(uintptr_t)list;
}
