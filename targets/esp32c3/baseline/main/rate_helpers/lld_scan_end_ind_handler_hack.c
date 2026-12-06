/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t f_lld_scan_end_ind_handler_hack(uint32_t, uint32_t,
                                               uint32_t, uint32_t);

typedef const uint8_t *(*plf_callback_t)(uint32_t, uint32_t,
                                        uint32_t, uint32_t);

uint32_t lld_scan_end_ind_handler_hack(uint32_t a0, uint32_t a1,
                                      uint32_t a2, uint32_t a3)
{
    plf_callback_t callback = (plf_callback_t)r_plf_funcs_p[60];
    const uint8_t *result = callback(a0, a1, a2, a3);

    if (result[35] == 0)
        return 0;

    return f_lld_scan_end_ind_handler_hack(a0, a1, a2, a3);
}
