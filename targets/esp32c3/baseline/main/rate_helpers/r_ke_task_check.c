/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_task_env[];

typedef uint32_t task_word_t __attribute__((__may_alias__));
typedef uint16_t task_halfword_t __attribute__((__may_alias__));

uint32_t r_ke_task_check(uint32_t task)
{
    uint32_t type = task & 0xffu;
    if (type > 31u)
        return 255u;

    uint32_t descriptor =
        *(const volatile task_word_t *)(ke_task_env + 4u * type);
    if (descriptor == 0u)
        return 255u;

    uint16_t limit =
        *(const volatile task_halfword_t *)((uintptr_t)descriptor + 8u);
    return (task >> 8) <= (uint32_t)limit ? task : 255u;
}
