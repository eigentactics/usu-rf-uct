/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t TASK_DESC_MISC[12];

uint32_t r_misc_init(uint32_t init_type)
{
    typedef uint32_t (*task_create_fn)(uint32_t, const void *);

    if (init_type != 0)
        return init_type;

    task_create_fn task_create = (task_create_fn)r_modules_funcs_p[89];
    return task_create(4u, TASK_DESC_MISC);
}
