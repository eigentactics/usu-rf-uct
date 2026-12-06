/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t listener_link_t __attribute__((__may_alias__));

/* The original tail call leaves free's outgoing a0 as the result. */
extern uint32_t free_with_a0(void *ptr) __asm__("free");

static uint32_t listener_link(uint32_t addr)
{
    return *(const listener_link_t *)((uintptr_t)addr + 20u);
}

uint32_t free_multicast_listener(uint32_t listener)
{
    uint32_t node = listener_link(listener);

    while (node != 0) {
        uint32_t next = listener_link(node);
        (void)free_with_a0((void *)(uintptr_t)node);
        node = next;
    }

    return free_with_a0((void *)(uintptr_t)listener);
}
