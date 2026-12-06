/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

uint32_t r_ke_mem_init(uint32_t type, uint32_t start, uint32_t size)
{
    const uintptr_t env = (uintptr_t)ke_env;
    const uint32_t aligned_start = (start + 3u) & ~UINT32_C(3);
    const uint32_t aligned_end = (start + size) & ~UINT32_C(3);
    const uint32_t result = (type + 16u) << 1;
    const uintptr_t block = (uintptr_t)aligned_start;

    *(volatile u32_alias *)(env + ((type + 4u) << 2) + 8u) = aligned_start;
    *(volatile u16_alias *)(block + 2u) = (uint16_t)(aligned_end - aligned_start);
    *(volatile u16_alias *)block = UINT16_C(0xa55a);
    *(volatile u32_alias *)(block + 4u) = 0;
    *(volatile u32_alias *)(block + 8u) = 0;
    *(volatile u16_alias *)(env + result + 8u) = (uint16_t)size;

    return result;
}
