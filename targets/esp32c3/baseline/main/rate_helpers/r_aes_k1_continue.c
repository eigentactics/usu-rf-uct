/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;

typedef uint32_t (*k1_check_fn)(void *, uint32_t);
typedef void (*k1_next_fn)(void *, void *, uint32_t, uint32_t);

uint32_t r_aes_k1_continue(void *context, uint32_t source)
{
    unsigned char *ctx = context;
    k1_check_fn check = (k1_check_fn)r_modules_funcs_p[208];
    uint32_t status = check(context, source);

    if (status == 0 || ctx[57] == 0)
        return status;

    /* Keep the external call and forward its actual return value. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    void *result = copy(ctx + 58, (const void *)(uintptr_t)source, 16);

    void **modules = r_modules_funcs_p;
    ctx[57] = 0;
    uint32_t length = ctx[56];
    k1_next_fn next = (k1_next_fn)modules[209];
    uint32_t parameter = (uint32_t)ctx[52]
                       | ((uint32_t)ctx[53] << 8)
                       | ((uint32_t)ctx[54] << 16)
                       | ((uint32_t)ctx[55] << 24);

    next(context, result, parameter, length);
    return 0;
}
