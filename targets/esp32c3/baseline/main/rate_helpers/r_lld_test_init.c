/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_test_env[];
extern void **r_ip_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef uint32_t (*ip_init_fn)(uint32_t);

uint32_t r_lld_test_init(uint32_t mode)
{
    if (mode == 1) {
        *(volatile alias_u32 *)(void *)lld_test_env = 0;
    } else if (mode == 2) {
        return ((ip_init_fn)r_ip_funcs_p[125])(0);
    }

    return mode;
}
