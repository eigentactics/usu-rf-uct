/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint32_t r_llm_scan_start(uint32_t, uint32_t);

uint32_t r_llm_scan_start_eco(uint32_t arg0, uint32_t arg1)
{
    typedef uint8_t *(*get_state_fn)(uint32_t, uint32_t);
    get_state_fn get_state = (get_state_fn)r_ip_funcs_p[581];
    uint8_t *state = get_state(arg0, arg1);

    if (state[0] != 0)
        *(uint32_t *)(void *)(state + 8) = 0;

    return r_llm_scan_start(arg0, arg1);
}
