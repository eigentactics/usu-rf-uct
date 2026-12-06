/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t lld_sync_env[];

uint32_t r_lld_sync_stop(void *arg)
{
    typedef void (*osi_fn)(void);
    typedef void (*ip_fn)(void *, uint32_t);

    ((osi_fn)r_osi_funcs_p[20 / 4])();

    uintptr_t slot = (uintptr_t)lld_sync_env + ((uintptr_t)arg << 2);
    uint8_t *env;
    memcpy(&env, (const void *)slot, sizeof env);

    uint32_t result = 12;
    if (env != 0) {
        uint8_t state = env[91];
        result = 0;

        if (state == 0) {
            ((ip_fn)r_ip_funcs_p[1720 / 4])(env, 0);
            ((ip_fn)r_ip_funcs_p[316 / 4])(arg, 0);
        } else if (state == 1) {
            env[91] = 2;
        }
    }

    ((osi_fn)r_osi_funcs_p[24 / 4])();
    return result;
}
