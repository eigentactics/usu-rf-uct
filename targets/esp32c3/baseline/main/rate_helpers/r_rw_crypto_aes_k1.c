/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

typedef void *(*aes_alloc_fn)(uint32_t, void *, void *, uint32_t);
typedef uint32_t (*aes_start_fn)(void *, void *, uint32_t, uint32_t);
typedef uint32_t context_word __attribute__((__may_alias__));

uint32_t r_rw_crypto_aes_k1(void *input, uint32_t arg1, uint32_t arg2,
                           uint32_t arg3, void *arg4, void *arg5,
                           uint32_t arg6)
{
    void **modules = r_modules_funcs_p;
    aes_alloc_fn alloc = (aes_alloc_fn)modules[796 / 4];
    unsigned char *ctx = alloc(76, modules[752 / 4], arg5, arg6);

    modules = r_modules_funcs_p;
    ctx[56] = (unsigned char)(uintptr_t)arg4;
    ctx[57] = 1;
    *(context_word *)(ctx + 52) = arg3;

    aes_start_fn start = (aes_start_fn)modules[836 / 4];
    return start(ctx, input, arg1, arg2);
}
