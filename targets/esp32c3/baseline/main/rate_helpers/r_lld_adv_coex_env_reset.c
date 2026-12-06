/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

uint32_t r_lld_adv_coex_env_reset(void *env)
{
    if (env == 0)
        return 0;

    typedef uint32_t (*reset_hook_t)(void *);
    reset_hook_t reset_hook = (reset_hook_t)r_modules_funcs_p[177];
    uint32_t result = reset_hook(env);

    unsigned char *bytes = env;
    *(volatile uint32_t *)(bytes + 152) = result;
    *(volatile unsigned char *)(bytes + 150) = 0;

    return result;
}
