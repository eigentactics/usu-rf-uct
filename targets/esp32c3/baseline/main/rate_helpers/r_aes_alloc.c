/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

uint32_t r_aes_alloc(void *arg, uint32_t word4, uint32_t word8,
                     uint32_t word20)
{
    typedef void *(*alloc_fn)(void *, uint32_t);

    alloc_fn alloc = (alloc_fn)(uintptr_t)r_modules_funcs_p[72];
    void *result = alloc(arg, 3u);
    volatile uint32_t *words = (volatile uint32_t *)result;

    words[5] = word20;
    words[1] = word4;
    words[2] = word8;

    return (uint32_t)(uintptr_t)result;
}
