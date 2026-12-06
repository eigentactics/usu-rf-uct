/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

typedef uint32_t (*platform_hook_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t r_lld_con_start_hook(uint32_t arg0, uint32_t arg1,
                              uint32_t arg2, uint32_t arg3)
{
    if (arg0 != 0) {
        platform_hook_fn hook = (platform_hook_fn)r_plf_funcs_p[60];
        uintptr_t result = (uintptr_t)hook(arg0, arg1, arg2, arg3);

        if (*(const volatile uint8_t *)(result + 24u) == 0)
            *(volatile uint8_t *)((uintptr_t)arg3 + 38u) = 0;
    }

    return 0;
}
