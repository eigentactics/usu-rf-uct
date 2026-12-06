/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

typedef uint32_t list_word_t __attribute__((__may_alias__));
typedef uint32_t (*assert_callback_t)(int, const char *, int);

uint32_t r_co_list_push_back_sublist(void *list, uint32_t first, void *last)
{
    volatile list_word_t *header = (volatile list_word_t *)list;
    uint32_t result = (uint32_t)(uintptr_t)list;

    if (first == 0)
        result = ((assert_callback_t)r_plf_funcs_p[2])(0, "co_list.c", 116);

    if (last == 0)
        result = ((assert_callback_t)r_plf_funcs_p[2])(0, "co_list.c", 117);

    if (header[0] == 0) {
        header[0] = first;
    } else {
        volatile list_word_t *old_tail =
            (volatile list_word_t *)(uintptr_t)header[1];
        old_tail[0] = first;
    }

    header[1] = (uint32_t)(uintptr_t)last;
    ((volatile list_word_t *)last)[0] = 0;

    return result;
}
