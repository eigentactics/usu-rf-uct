/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void *p_ble_util_buf_env;

uint32_t r_ble_util_buf_llcp_tx_alloc(void)
{
    typedef void (*osi_hook_t)(void);
    typedef uint32_t (*alloc_hook_t)(void *);

    ((osi_hook_t)r_osi_funcs_p[5])();

    uint32_t result =
        ((alloc_hook_t)r_modules_funcs_p[16])(p_ble_util_buf_env);

    ((osi_hook_t)r_osi_funcs_p[6])();

    return result;
}
