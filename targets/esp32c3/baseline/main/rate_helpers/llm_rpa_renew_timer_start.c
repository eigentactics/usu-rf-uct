/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void *p_llm_env;

uint32_t llm_rpa_renew_timer_start(void)
{
    typedef uint32_t (*timer_check_fn)(uint32_t, uint32_t);
    typedef uint32_t (*timer_set_fn)(uint32_t, uint32_t, uint32_t);

    uint32_t result = ((timer_check_fn)r_modules_funcs_p[44])(6u, 0u);
    if (result != 0u)
        return result;

    const unsigned char *env = p_llm_env;
    uint32_t timeout = (uint32_t)env[196] | ((uint32_t)env[197] << 8);

    return ((timer_set_fn)r_modules_funcs_p[49])(6u, 0u, timeout * 100u);
}
