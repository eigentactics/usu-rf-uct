/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*push_front_fn)(void *, void *);

/* The list and its nodes store link addresses as 32-bit words. */
typedef uint32_t link_word __attribute__((__may_alias__));

uint32_t r_co_list_insert_after(void *list, uint32_t after, void *node)
{
    if (node == 0)
        ((assert_fn)r_plf_funcs_p[2])(0, "co_list.c", 428);

    if (after != 0) {
        volatile link_word *links = (volatile link_word *)list;
        uint32_t current = links[0];

        while (current != 0) {
            volatile link_word *next =
                (volatile link_word *)(uintptr_t)current;

            if (current == after) {
                uint32_t successor = *next;
                uint32_t node_addr = (uint32_t)(uintptr_t)node;

                if (successor == 0)
                    links[1] = node_addr;

                *(volatile link_word *)node = successor;
                *next = node_addr;
                return (uint32_t)(uintptr_t)list;
            }

            current = *next;
        }
    }

    return ((push_front_fn)r_modules_funcs_p[17])(list, node);
}
