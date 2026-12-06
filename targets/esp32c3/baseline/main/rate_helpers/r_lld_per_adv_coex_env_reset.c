/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;

uint32_t r_lld_per_adv_coex_env_reset(void *env)
{
    if (env == 0)
        return 0;

    uint32_t (*callback)(void *);
    memcpy(&callback, (const unsigned char *)r_modules_funcs_p + 708,
           sizeof callback);

    uint32_t result = callback(env);
    memcpy((unsigned char *)env + 92, &result, sizeof result);
    return result;
}
