/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

uint32_t llm_exception_list_init(void)
{
    typedef uint8_t *(*get_env_fn)(void);
    typedef uint32_t (*init_entry_fn)(void *);

    uint8_t *env = ((get_env_fn)r_ip_funcs_p[585])();

    ((init_entry_fn)r_modules_funcs_p[11])(env + 44);
    return ((init_entry_fn)r_modules_funcs_p[11])(env + 52);
}
