/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t aes_k3_salt[];

typedef void *(*k3_alloc_fn)(uint32_t, void *, uint32_t, uint32_t);
typedef uint32_t (*k3_start_fn)(void *, uint8_t *, void *, uint32_t);

uint32_t r_rw_crypto_aes_k3(void *input, uint32_t arg1, uint32_t arg2)
{
    void **table = r_modules_funcs_p;
    k3_alloc_fn alloc = (k3_alloc_fn)table[796 / 4];
    void *continuation = table[760 / 4];

    void *context = alloc(72, continuation, arg1, arg2);
    ((unsigned char *)context)[52] = 1;

    table = r_modules_funcs_p;
    k3_start_fn start = (k3_start_fn)table[836 / 4];
    return start(context, aes_k3_salt, input, 16);
}
