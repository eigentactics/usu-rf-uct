/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_lld_cca_chan_handle(uint32_t arg)
{
    typedef void (*first_handler_t)(uint32_t);
    typedef uint32_t (*second_handler_t)(uint32_t);

    ((first_handler_t)r_ip_funcs_p[611])(arg);

    /* Reload the table pointer after the first handler returns. */
    return ((second_handler_t)r_ip_funcs_p[612])(arg);
}
