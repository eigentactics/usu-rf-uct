/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

typedef uint32_t word32_alias __attribute__((__may_alias__));
typedef uint32_t (*assert_handler_fn)(uint32_t, const char *, uint32_t);

uint32_t r_co_list_push_front(void *list, void *element)
{
    uint32_t result = (uint32_t)(uintptr_t)list;
    volatile word32_alias *head = (volatile word32_alias *)list;
    volatile word32_alias *tail =
        (volatile word32_alias *)((unsigned char *)list + 4);
    uint32_t element_addr = (uint32_t)(uintptr_t)element;

    if (element == 0) {
        assert_handler_fn handler = (assert_handler_fn)r_plf_funcs_p[2];
        result = handler(0, "co_list.c", 157);
    }

    uint32_t old_head = *head;
    if (old_head == 0)
        *tail = element_addr;

    *(volatile word32_alias *)element = old_head;
    *head = element_addr;

    return result;
}
