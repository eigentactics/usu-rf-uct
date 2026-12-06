/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void *queue_link_t __attribute__((__may_alias__));

uint32_t r_ke_queue_insert(void *queue, void *node, uint32_t compare_addr)
{
    volatile queue_link_t *links = queue;
    uint32_t (*compare)(void *, void *) =
        (uint32_t (*)(void *, void *))(uintptr_t)compare_addr;
    void *current = links[0];
    void *previous = 0;
    uint32_t result = (uint32_t)(uintptr_t)queue;

    while (current != 0) {
        result = compare(node, current);
        if (result != 0)
            break;

        previous = current;
        current = *(volatile queue_link_t *)current;
    }

    if (current == 0)
        links[1] = node;

    *(volatile queue_link_t *)node = current;
    if (previous != 0)
        *(volatile queue_link_t *)previous = node;
    else
        links[0] = node;

    return result;
}
