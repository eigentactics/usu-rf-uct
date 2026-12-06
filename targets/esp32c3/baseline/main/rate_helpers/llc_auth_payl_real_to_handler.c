/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t f_llc_auth_payl_real_to_handler(void *, uint32_t, uint32_t,
                                               uint32_t);

typedef const uint8_t *(*plf_callback_t)(void *, uint32_t, uint32_t,
                                        uint32_t);

uint32_t llc_auth_payl_real_to_handler(void *arg0, uint32_t arg1,
                                      uint32_t arg2, uint32_t arg3)
{
    plf_callback_t callback = (plf_callback_t)r_plf_funcs_p[60];
    const uint8_t *state = callback(arg0, arg1, arg2, arg3);

    if (state[32] == 0)
        return 0;

    return f_llc_auth_payl_real_to_handler(arg0, arg1, arg2, arg3);
}
