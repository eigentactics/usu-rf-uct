/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t f_llc_op_le_ping_ind_handler(void *, uint32_t, uint32_t,
                                           uint32_t);

uint32_t llc_op_le_ping_ind_handler(void *arg0, uint32_t arg1, uint32_t arg2,
                                   uint32_t arg3)
{
    typedef const unsigned char *(*platform_fn)(void *, uint32_t, uint32_t,
                                                 uint32_t);
    platform_fn fn = (platform_fn)r_plf_funcs_p[240 / sizeof(void *)];
    const unsigned char *config = fn(arg0, arg1, arg2, arg3);

    if (config[32] == 0)
        return 0;

    return f_llc_op_le_ping_ind_handler(arg0, arg1, arg2, arg3);
}
