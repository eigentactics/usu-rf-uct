/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;
extern uint8_t aes_k2_salt[];

typedef uint8_t *(*k2_alloc_fn)(uint32_t, void *, uint32_t, uint32_t);
typedef uint32_t (*k2_start_fn)(void *, uint8_t *, void *, uint32_t);

uint32_t r_rw_crypto_aes_k2(void *input, uint32_t data_addr,
                           uint32_t data_len, uint32_t context,
                           uint32_t alloc_arg)
{
    void **modules = r_modules_funcs_p;
    k2_alloc_fn alloc = (k2_alloc_fn)modules[796 / 4];
    void *alloc_param = modules[744 / 4];
    uint8_t work_len = (uint8_t)(data_len + 17u);
    uint8_t *work = alloc((uint32_t)work_len + 108u, alloc_param, 0u,
                          alloc_arg);

    *(uint32_t *)(work + 52) = context;
    work[57] = work_len;
    work[56] = 0;

    /* Keep the external call even when the copy could be optimized away. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(work + 107, (const void *)(uintptr_t)data_addr, (size_t)data_len);

    modules = r_modules_funcs_p;
    k2_start_fn start = (k2_start_fn)modules[836 / 4];
    return start(work, aes_k2_salt, input, 16u);
}
