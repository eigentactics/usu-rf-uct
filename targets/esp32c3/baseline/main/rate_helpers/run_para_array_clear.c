/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t clear_word_t __attribute__((__may_alias__));

uint32_t run_para_array_clear(void *base, void *start_arg)
{
    uint32_t index = (uint16_t)(uintptr_t)start_arg;
    uintptr_t address = (uintptr_t)base + index * 4u;

    for (; index < 20u; ++index) {
        *(volatile clear_word_t *)address = 0;
        address += 4u;
    }

    return (uint32_t)address;
}
