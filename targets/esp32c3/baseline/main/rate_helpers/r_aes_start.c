/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t aes_env[];
extern void **r_modules_funcs_p;

typedef uint32_t (*aes_enqueue_fn)(void *, void *);
typedef uint32_t (*aes_begin_fn)(uint32_t, uint32_t);
typedef uint32_t aes_word __attribute__((__may_alias__));

uint32_t r_aes_start(void *request, uint32_t arg1, uint32_t arg2)
{
    uint8_t *req = request;
    volatile uint8_t *busy = &aes_env[8];
    aes_enqueue_fn enqueue = (aes_enqueue_fn)r_modules_funcs_p[17];
    uint32_t result = enqueue(aes_env, request);

    uint8_t was_busy = *busy;
    *(volatile aes_word *)(req + 12) = arg1;
    *(volatile aes_word *)(req + 16) = arg2;

    if (was_busy != 0)
        return result;

    *busy = 1;
    aes_begin_fn begin = (aes_begin_fn)r_modules_funcs_p[164];
    return begin(arg1, arg2);
}
