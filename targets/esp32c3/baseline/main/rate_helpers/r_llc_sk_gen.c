/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t (*sk_gen_dispatch_t)(uint32_t, uint32_t, uint32_t,
                                     uint32_t, uint32_t);

uint32_t r_llc_sk_gen(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    void **ip_table = r_ip_funcs_p;
    void **modules_table = r_modules_funcs_p;
    uint32_t callback = (uint32_t)(uintptr_t)ip_table[1400 / 4];
    sk_gen_dispatch_t dispatch = (sk_gen_dispatch_t)modules_table[812 / 4];

    return dispatch(arg1, arg2, 1u, callback, arg0);
}
