/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original tail-calls free, leaving its resulting a0 unchanged.
   This declaration exposes that register value on RV32. */
extern uint32_t free_with_a0(void *ptr) __asm__("free");

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t free_txt_list_with_explicit_value_len(uint32_t list, uint32_t count)
{
    if (list == 0 || count == 0)
        return list;

    uint32_t entry = list;
    uint8_t index = 0;

    do {
        uint32_t key = *(const alias_u32 *)(uintptr_t)entry;
        if (key != 0)
            (void)free_with_a0((void *)(uintptr_t)key);

        uint32_t value = *(const alias_u32 *)(uintptr_t)(entry + 4u);
        if (value != 0)
            (void)free_with_a0((void *)(uintptr_t)value);

        index = (uint8_t)(index + 1u);
        entry += 12u;
    } while ((uint32_t)index < count);

    return free_with_a0((void *)(uintptr_t)list);
}
