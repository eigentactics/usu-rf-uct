/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;

typedef uint32_t (*aes_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*aes_start_fn)(uint32_t, uint32_t, uint32_t);

uint32_t r_rw_crypto_aes_encrypt(uint32_t arg0, uint32_t arg1,
                                 uint32_t arg2, uint32_t arg3,
                                 uint32_t arg4)
{
    aes_alloc_fn alloc = (aes_alloc_fn)r_modules_funcs_p[796 / 4];

    if (arg2 == 0) {
        uint32_t req = alloc(24, 0, arg3, arg4);
        aes_start_fn start = (aes_start_fn)r_modules_funcs_p[804 / 4];
        return start(req, arg0, arg1);
    }

    uint32_t req = alloc(56, 0, arg3, arg4);
    uint32_t first = req + 24;
    uint32_t second = req + 40;

    /* Keep both external calls and use the second call's actual return. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy((void *)(uintptr_t)first, (const void *)(uintptr_t)arg0, 16);
    void *copied = copy((void *)(uintptr_t)second,
                        (const void *)(uintptr_t)arg1, 16);

    aes_start_fn start = (aes_start_fn)r_modules_funcs_p[804 / 4];
    return start(req, first, (uint32_t)(uintptr_t)copied);
}
