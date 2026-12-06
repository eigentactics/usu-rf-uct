/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t ke_task_env[];
extern void **r_modules_funcs_p;

/* Keep the external memset call even when built-in optimizations are enabled. */
extern void *ke_task_memset(void *, int, size_t) __asm__("memset");

uint32_t r_ke_task_init(void)
{
    ke_task_memset(ke_task_env, 0, 124);

    void **modules = r_modules_funcs_p;
    uint32_t (*task_create)(uint32_t, const void *) =
        (uint32_t (*)(uint32_t, const void *))modules[64];
    const void *descriptor = modules[95];

    return task_create(3, descriptor);
}
