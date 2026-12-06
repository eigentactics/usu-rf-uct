/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

uint32_t r_assert_err(uint32_t unused, uint32_t arg1, uint32_t arg2)
{
    typedef void (*assert_fn)(uint32_t, uint32_t, uint32_t, uint32_t,
                              uint32_t);

    (void)unused;
    assert_fn handler = (assert_fn)r_modules_funcs_p[632 / 4];
    handler(arg1, arg2, 0, 0, 1);

    __asm__ volatile ("lw a5, 0(zero)\n\t"
                      "ebreak"
                      :
                      :
                      : "a5", "memory");
    __builtin_unreachable();
}
