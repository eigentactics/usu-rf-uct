/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t sch_arb_env[];

typedef uint32_t (*module_init_fn)(void *);
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_sch_arb_init(uint32_t arg)
{
    uint32_t mode = (arg - 1u) & 0xffu;

    if (mode <= 1u) {
        ((module_init_fn)r_modules_funcs_p[11])(sch_arb_env);
        uint32_t result =
            ((module_init_fn)r_modules_funcs_p[11])(sch_arb_env + 12);
        *(volatile alias_u32 *)(sch_arb_env + 8) = 0;
        return result;
    }

    return mode;
}
