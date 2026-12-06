/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef void (*ll_unknown_rsp_callback_t)(uint32_t, uint32_t,
                                          uint32_t, uint32_t);

uint32_t ll_unknown_rsp_handler(uint32_t arg0, uint32_t arg1)
{
    ll_unknown_rsp_callback_t callback =
        (ll_unknown_rsp_callback_t)r_ip_funcs_p[412];

    callback(arg0, 0u, 1u, arg1);
    return 0u;
}
