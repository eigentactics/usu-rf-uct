/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef void (*reject_callback_t)(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t ll_reject_ind_handler(uint32_t arg0, uint32_t arg1)
{
    ((reject_callback_t)r_ip_funcs_p[412])(arg0, 0u, 2u, arg1);
    ((reject_callback_t)r_ip_funcs_p[412])(arg0, 1u, 2u, arg1);
    return 0u;
}
