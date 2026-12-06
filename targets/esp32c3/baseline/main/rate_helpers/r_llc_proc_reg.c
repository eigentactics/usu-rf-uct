/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t llc_word_t __attribute__((__may_alias__));
typedef uint32_t (*llc_state_get_fn)(uint32_t);
typedef uint32_t (*llc_state_set_fn)(uint32_t, uint32_t);
typedef void (*llc_assert_fn)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_llc_proc_reg(uint32_t link, uint32_t proc, uint32_t value)
{
    const uint32_t task = (link << 8) | UINT32_C(1);
    const uint32_t state = ((llc_state_get_fn)r_modules_funcs_p[84])(task);
    const uintptr_t env_entry = (uintptr_t)llc_env + (link << 2);
    const uint32_t env = *(const volatile llc_word_t *)env_entry;

    if (proc > 1)
        ((llc_assert_fn)r_plf_funcs_p[3])(link, proc, "llc.c", 472);

    volatile llc_word_t *const slot =
        (volatile llc_word_t *)((uintptr_t)env + (proc << 2));

    if (*slot != 0)
        ((llc_assert_fn)r_plf_funcs_p[3])(link, proc, "llc.c", 473);

    *slot = value;

    if (state == 255)
        ((llc_assert_fn)r_plf_funcs_p[3])(link, 255, "llc.c", 480);

    const uint32_t mask = UINT32_C(1) << (proc & UINT32_C(31));
    return ((llc_state_set_fn)r_modules_funcs_p[85])(
        task, (uint8_t)(state | mask));
}
