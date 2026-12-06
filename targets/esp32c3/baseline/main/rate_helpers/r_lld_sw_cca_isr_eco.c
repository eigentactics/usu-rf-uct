/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t r_lld_sw_cca_isr(uint32_t, uint32_t, uint32_t);

typedef const volatile uint8_t *(*plf_callback_t)(uint32_t, uint32_t,
                                                 uint32_t);
typedef uint32_t (*ip_callback_t)(int32_t, uint32_t, uint32_t);

uint32_t r_lld_sw_cca_isr_eco(uint32_t a0, uint32_t a1, uint32_t a2)
{
    const volatile uint8_t *state =
        ((plf_callback_t)r_plf_funcs_p[240 / 4])(a0, a1, a2);

    if (state[25] == 2) {
        int32_t low_byte = (int32_t)(a0 & UINT32_C(0xff));
        int32_t signed_arg = low_byte < 128 ? low_byte : low_byte - 256;

        return ((ip_callback_t)r_ip_funcs_p[2504 / 4])(signed_arg, a1, a2);
    }

    return r_lld_sw_cca_isr(a0, a1, a2);
}
