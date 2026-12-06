/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_llm_deinit(uint32_t arg)
{
    if (arg == 2u) {
        typedef uint32_t (*deinit_fn)(uint32_t);
        deinit_fn deinit = (deinit_fn)r_ip_funcs_p[1352u / sizeof(void *)];
        return deinit(arg);
    }

    return arg;
}
