/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint32_t r_lld_adv_start(void *, uint32_t);

typedef void *(*adv_lookup_fn)(void *, uint32_t);
typedef uint32_t (*adv_hook_fn)(uint32_t, uint8_t *, void *, uint32_t);

uint32_t r_lld_adv_start_eco(void *params, uint32_t arg)
{
    uint8_t status = 12;
    adv_lookup_fn lookup = (adv_lookup_fn)r_ip_funcs_p[581];
    volatile uint8_t *env = lookup(params, arg);

    if (env[0] != 0)
        *(volatile uint32_t *)(env + 12) = 0;

    adv_hook_fn hook = (adv_hook_fn)r_ip_funcs_p[512];
    if (hook(1, &status, params, arg) == 0) {
        status = (uint8_t)r_lld_adv_start(params, arg);
        hook = (adv_hook_fn)r_ip_funcs_p[512];
        (void)hook(0, &status, params, arg);
    }

    return status;
}
