/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t coex_schm_btdm_env[12];
extern void **r_osi_funcs_p;
extern uint32_t coex_schm_process_in_active(void);

typedef uint32_t (*coex_osi_fn_t)(void);

uint32_t coex_schm_process(void)
{
    coex_osi_fn_t check = (coex_osi_fn_t)r_osi_funcs_p[236 / 4];

    if (check() == 0)
        return coex_schm_process_in_active();

    coex_schm_btdm_env[7] = 1;
    return ((coex_osi_fn_t)r_osi_funcs_p[240 / 4])();
}
