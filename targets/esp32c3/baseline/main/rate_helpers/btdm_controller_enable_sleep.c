/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t btdm_controller_enable_sleep(uint32_t arg)
{
    typedef const uint8_t *(*get_config_fn)(uint32_t);
    typedef uint32_t (*enable_sleep_fn)(uint32_t);

    const uint8_t *config = ((get_config_fn)r_plf_funcs_p[14])(arg);

    if (config[14] == 1u)
        return ((enable_sleep_fn)r_plf_funcs_p[16])(arg);

    return (uint32_t)(uintptr_t)config;
}
