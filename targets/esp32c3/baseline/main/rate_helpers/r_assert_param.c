/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

uint32_t r_assert_param(uint32_t p0, uint32_t p1, uint32_t p2, uint32_t p3)
{
    typedef void (*assert_callback_t)(uint32_t, uint32_t, uint32_t,
                                      uint32_t, uint32_t);

    assert_callback_t callback =
        (assert_callback_t)(uintptr_t)r_modules_funcs_p[632 / 4];

    callback(p2, p3, p0, p1, UINT32_C(1));

    /* Preserve the faulting load and the breakpoint if the load completes. */
    __asm__ volatile ("lw a5, 0(zero)\n\t"
                      "ebreak"
                      :
                      :
                      : "a5", "memory");
    __builtin_unreachable();
}
