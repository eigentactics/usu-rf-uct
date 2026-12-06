/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_per_adv_env[];
extern void **r_modules_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) env_word_t;
typedef uint32_t (*cleanup_fn_t)(uint32_t);

uint32_t r_lld_per_adv_cleanup(uint32_t index)
{
    uint32_t offset = index << 2;
    volatile env_word_t *slot =
        (volatile env_word_t *)((uintptr_t)lld_per_adv_env + offset);
    uint32_t value = *slot;

    if (value == 0)
        return 0;

    cleanup_fn_t cleanup = (cleanup_fn_t)r_modules_funcs_p[68];
    uint32_t result = cleanup(value);
    *slot = 0;
    return result;
}
