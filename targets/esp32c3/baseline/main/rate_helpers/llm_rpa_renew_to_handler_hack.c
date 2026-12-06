/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void *p_llm_env;

uint32_t llm_rpa_renew_to_handler_hack(void)
{
    typedef uint32_t (*check_fn)(void);
    typedef void (*timer_fn)(uint32_t, uint32_t, uint32_t);
    typedef void (*update_fn)(void);

    if (((check_fn)r_ip_funcs_p[321])() != 0u) {
        const unsigned char *env = (const unsigned char *)p_llm_env;
        uint32_t interval = (uint32_t)env[196] | ((uint32_t)env[197] << 8);

        ((timer_fn)r_modules_funcs_p[49])(6u, 0u, interval * 100u);
    }

    ((update_fn)r_ip_funcs_p[165])();
    return 0u;
}
