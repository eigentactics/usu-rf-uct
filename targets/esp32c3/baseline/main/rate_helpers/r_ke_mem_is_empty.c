/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];
extern void **r_osi_funcs_p;

typedef uint16_t load16_t __attribute__((__may_alias__));
typedef uint32_t load32_t __attribute__((__may_alias__));
typedef void (*osi_hook_t)(uint32_t);

uint32_t r_ke_mem_is_empty(uint32_t type)
{
    uint32_t arg = (type + 16u) << 1;
    uint32_t heap_offset = ((type + 4u) << 2) + 8u;

    uint32_t size = *(const volatile load16_t *)(ke_env + arg + 8u);
    void *volatile *osi = *(void **volatile *)&r_osi_funcs_p;
    osi_hook_t enter = (osi_hook_t)osi[5];
    uint32_t heap = *(const volatile load32_t *)(ke_env + heap_offset);

    enter(arg);

    osi = *(void **volatile *)&r_osi_funcs_p;
    uint32_t free_size =
        *(const volatile load16_t *)(uintptr_t)(heap + 2u);
    uint32_t capacity = ((heap + size) & ~(uint32_t)3u) - heap;
    osi_hook_t leave = (osi_hook_t)osi[6];
    uint32_t empty = (free_size == capacity);

    leave(empty);
    return empty;
}
