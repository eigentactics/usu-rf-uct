/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_lld_env;
extern void **r_modules_funcs_p;

uint32_t r_lld_sw_cca_isr(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    typedef uint32_t (*handler_t)(uint32_t, uint32_t, uint32_t);

    if (arg2 == 0) {
        uint8_t *env = p_lld_env;
        env[260] = (uint8_t)arg0;
        env[261] = (uint8_t)arg1;
    }

    return ((handler_t)r_modules_funcs_p[66])(13u, arg1, arg2);
}
