/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t esp_get_ble_isr_err_counter(uint32_t index)
{
    typedef const volatile uint32_t *(*get_state_fn)(uint32_t);
    get_state_fn get_state = (get_state_fn)r_ip_funcs_p[582];
    const volatile uint32_t *state = get_state(index);

    if (index > 22u)
        return 0;

    return state[index];
}
