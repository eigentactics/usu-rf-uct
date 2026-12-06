/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

typedef uint32_t list_word_t __attribute__((__may_alias__));
typedef uint32_t (*assert_hook_t)(const char *, const char *, int);

uint32_t r_co_list_push_back(void *list, void *node)
{
    volatile list_word_t *links = (volatile list_word_t *)list;
    uint32_t node_addr = (uint32_t)(uintptr_t)node;
    uint32_t result = (uint32_t)(uintptr_t)list;

    if (node == 0) {
        assert_hook_t hook = (assert_hook_t)r_plf_funcs_p[2];
        result = hook(0, "co_list.c", 86);
    }

    if (links[0] == 0) {
        links[0] = node_addr;
    } else {
        volatile list_word_t *tail =
            (volatile list_word_t *)(uintptr_t)links[1];
        *tail = node_addr;
    }

    links[1] = node_addr;

    /* Keep the final store even if the assertion hook returns. */
    __asm__ volatile ("sw zero, 0(%0)" : : "r"(node) : "memory");

    return result;
}
