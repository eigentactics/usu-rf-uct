/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

typedef uint32_t (*assert_warn_fn)(uint32_t, uint32_t, uint32_t,
                                   uint32_t, uint32_t);

uint32_t r_assert_warn(uint32_t arg0, uint32_t arg1,
                       uint32_t arg2, uint32_t arg3)
{
    assert_warn_fn fn = (assert_warn_fn)r_modules_funcs_p[158];
    return fn(arg2, arg3, arg0, arg1, 0u);
}
