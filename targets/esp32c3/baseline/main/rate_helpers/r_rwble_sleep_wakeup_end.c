/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwble_env[];
extern void **r_plf_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) rwble_word_t;
typedef uint32_t (*rwble_wakeup_fn_t)(uint32_t);

uint32_t r_rwble_sleep_wakeup_end(void)
{
    const volatile rwble_word_t *env =
        (const volatile rwble_word_t *)(const void *)rwble_env;

    *(volatile uint32_t *)(uintptr_t)0x6003100cU = env[0];

    void *volatile *funcs = *(void **volatile *)&r_plf_funcs_p;
    uint32_t arg = env[1];
    rwble_wakeup_fn_t wakeup = (rwble_wakeup_fn_t)funcs[32];
    return wakeup(arg);
}
