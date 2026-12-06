/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint32_t r_lld_init_start(uint32_t);

typedef uint32_t (*init_start_hook_t)(uint32_t, uint8_t *, uint32_t);

uint32_t r_lld_init_start_hack(uint32_t arg)
{
    uint8_t status = 12;
    init_start_hook_t hook = (init_start_hook_t)(uintptr_t)r_ip_funcs_p[526];

    if (hook(1, &status, arg) == 0) {
        status = (uint8_t)r_lld_init_start(arg);
        hook = (init_start_hook_t)(uintptr_t)r_ip_funcs_p[526];
        (void)hook(0, &status, arg);
    }

    return status;
}
