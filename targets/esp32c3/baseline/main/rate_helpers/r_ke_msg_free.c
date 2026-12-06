/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

uint32_t r_ke_msg_free(void *message)
{
    typedef uint32_t (*msg_free_fn)(void *message);
    return ((msg_free_fn)r_modules_funcs_p[68])(message);
}
