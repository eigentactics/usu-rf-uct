/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) task_word_t;
typedef uint32_t (*recycle_callback_t)(void *);

uint32_t r_btdm_task_recycle_hack(void *task)
{
    if (task == 0)
        return 0;

    unsigned char *base = task;
    uint32_t flags = *(task_word_t *)base;
    if ((flags & UINT32_C(0x80000000)) == 0)
        return (uint32_t)(uintptr_t)task;

    task_word_t *slot = (task_word_t *)(base + 4);
    uint32_t value = *slot;
    if (value == 0)
        return 0;

    recycle_callback_t recycle = (recycle_callback_t)r_osi_funcs_p[31];
    uint32_t result = recycle((void *)(uintptr_t)value);
    *slot = 0;
    return result;
}
