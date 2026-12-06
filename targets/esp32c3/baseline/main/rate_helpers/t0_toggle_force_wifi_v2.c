/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t force_w_on;
extern uint32_t timer0_wifi_pti_low;
extern uint32_t timer0_wifi_pti_high;
extern uint32_t force_coex_timer0_wifi_pti_v2(uint32_t);

uint32_t t0_toggle_force_wifi_v2(void)
{
    volatile uint32_t *const reg0 = (volatile uint32_t *)(uintptr_t)0x6001f000u;
    volatile uint32_t *const reg7c = (volatile uint32_t *)(uintptr_t)0x6001f07cu;

    *reg0 |= 0x400u;
    *reg7c |= 1u;

    if (force_w_on != 0u) {
        uint32_t result = force_coex_timer0_wifi_pti_v2(timer0_wifi_pti_low);
        force_w_on = 0u;
        return result;
    }

    uint32_t result = force_coex_timer0_wifi_pti_v2(timer0_wifi_pti_high);
    force_w_on = 1u;
    return result;
}
