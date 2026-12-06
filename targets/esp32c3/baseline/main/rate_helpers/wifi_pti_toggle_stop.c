/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t force_coex_timer0_wifi_pti_v2(uint32_t);

uint32_t wifi_pti_toggle_stop(void)
{
    volatile uint32_t *const timer0_config =
        (volatile uint32_t *)(uintptr_t)0x6001f000u;
    volatile uint32_t *const timer0_interrupt_clear =
        (volatile uint32_t *)(uintptr_t)0x6001f07cu;

    *timer0_config &= 0x7fffffffu;
    *timer0_interrupt_clear |= 1u;

    return force_coex_timer0_wifi_pti_v2(0u);
}
