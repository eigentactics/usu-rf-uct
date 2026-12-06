/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stdlib.h>

uint32_t free_subtype_list(uint32_t list, uint32_t count)
{
    if (list == 0)
        return 0;

    const uint32_t end = list + (count << 2);
    for (uint32_t cursor = list; cursor != end; cursor += 4) {
        uint32_t entry;
        __asm__ volatile ("lw %0, 0(%1)"
                          : "=r"(entry)
                          : "r"(cursor)
                          : "memory");
        if (entry != 0)
            free((void *)(uintptr_t)entry);
    }

    /* The original tail call exposes the value free leaves in a0. */
    register uint32_t result __asm__("a0") = list;
    __asm__ volatile ("call free"
                      : "+r"(result)
                      :
                      : "ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6",
                        "a1", "a2", "a3", "a4", "a5", "a6", "a7", "memory");
    return result;
}
