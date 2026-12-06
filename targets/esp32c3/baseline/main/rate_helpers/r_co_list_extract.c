/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) list_word;
typedef void (*list_assert_fn)(uint32_t, const char *, int);
typedef void (*list_assert_param_fn)(int32_t, uint32_t, const char *, int);

uint32_t r_co_list_extract(void *list, uint32_t target)
{
    volatile list_word *header = list;
    uint32_t previous = 0;

    if (list == 0)
        ((list_assert_fn)r_plf_funcs_p[2])(0, "co_list.c", 212);

    uint32_t current = header[0];
    while (current != 0) {
        volatile list_word *link = (volatile list_word *)(uintptr_t)current;

        if (current == target) {
            uint32_t next = *link;
            if (previous != 0)
                *(volatile list_word *)(uintptr_t)previous = next;
            else
                header[0] = next;

            if (header[1] == target)
                header[1] = previous;
            return 1;
        }

        uint32_t head = header[0];
        int32_t high = (int32_t)(current >> 16);
        if (high >= 32768)
            high -= 65536;
        uint32_t low = current & UINT32_C(0xffff);

        if (head == *link)
            ((list_assert_param_fn)r_plf_funcs_p[3])(high, low, "co_list.c", 229);

        if (*link == current)
            ((list_assert_param_fn)r_plf_funcs_p[3])(high, low, "co_list.c", 230);

        previous = current;
        current = *link;
    }

    return 0;
}
