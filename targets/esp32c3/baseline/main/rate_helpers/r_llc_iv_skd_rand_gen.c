/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

uint32_t r_llc_iv_skd_rand_gen(uint32_t arg)
{
    typedef uint32_t (*module_fn_t)(uint32_t, uint32_t);

    void **ip_funcs = r_ip_funcs_p;
    void **module_funcs = r_modules_funcs_p;
    uint32_t first_arg = (uint32_t)(uintptr_t)ip_funcs[350];
    module_fn_t dispatch = (module_fn_t)(uintptr_t)module_funcs[205];

    return dispatch(first_arg, arg);
}
