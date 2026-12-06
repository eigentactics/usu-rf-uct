/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t list_word __attribute__((__may_alias__));
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*insert_fn)(void *, void *);

uint32_t r_co_list_insert_before(void *list, uint32_t before, void *node)
{
    if (node == 0)
        ((assert_fn)r_plf_funcs_p[2])(0, "co_list.c", 383);

    if (before != 0) {
        uint32_t current = *(const list_word *)list;
        uint32_t previous = 0;

        while (current != before && current != 0) {
            previous = current;
            current = *(const list_word *)(uintptr_t)current;
        }

        if (previous != 0) {
            *(list_word *)(uintptr_t)previous = (uint32_t)(uintptr_t)node;
            *(list_word *)node = current;
            return (uint32_t)(uintptr_t)list;
        }
    }

    return ((insert_fn)r_modules_funcs_p[19])(list, node);
}
