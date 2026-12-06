/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t f_llc_op_encrypt_ind_handler(void *, uint32_t, uint32_t,
                                            uint32_t);

uint32_t llc_op_encrypt_ind_handler(void *arg0, uint32_t arg1,
                                   uint32_t arg2, uint32_t arg3)
{
    typedef const unsigned char *(*platform_fn_t)(void *, uint32_t,
                                                  uint32_t, uint32_t);
    platform_fn_t platform_fn = (platform_fn_t)r_plf_funcs_p[240u / 4u];
    const unsigned char *state = platform_fn(arg0, arg1, arg2, arg3);

    if (state[32] == 0)
        return 0;

    return f_llc_op_encrypt_ind_handler(arg0, arg1, arg2, arg3);
}
