/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t aes_k4_salt[];

typedef uint8_t *(*k4_alloc_fn)(uint32_t, void *, uint32_t, uint32_t);
typedef uint32_t (*k4_start_fn)(uint8_t *, uint8_t *, void *, uint32_t);

uint32_t r_rw_crypto_aes_k4(void *input, uint32_t arg1, uint32_t arg2)
{
    void **table = r_modules_funcs_p;
    k4_alloc_fn alloc = (k4_alloc_fn)table[796 / 4];
    uint8_t *context = alloc(72, table[788 / 4], arg1, arg2);

    context[52] = 1;

    k4_start_fn start = (k4_start_fn)r_modules_funcs_p[836 / 4];
    return start(context, aes_k4_salt, input, 16);
}
