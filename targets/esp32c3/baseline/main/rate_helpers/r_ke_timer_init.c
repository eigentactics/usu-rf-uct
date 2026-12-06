/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

uint32_t r_ke_timer_init(void)
{
    typedef void (*timer_callback_t)(void);
    typedef uint32_t (*register_callback_t)(uint32_t, timer_callback_t);

    void **modules = r_modules_funcs_p;
    register_callback_t register_callback = (register_callback_t)modules[64];
    timer_callback_t callback = (timer_callback_t)modules[48];

    return register_callback(4u, callback);
}
