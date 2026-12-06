/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t timer0_wifi_pti_high;
extern uint32_t timer0_wifi_pti_low;

extern void interrupt_set_wrapper(uint32_t, uint32_t, uint32_t, uint32_t);
extern void interrupt_handler_set_wrapper(uint32_t, void (*)(void *), void *);
extern void t0_toggle_force_wifi_v2(void *);
extern void t0_start_toggle(uint32_t);
extern uint32_t interrupt_on_wrapper(uint32_t);

uint32_t wifi_pti_toggle_start(uint32_t high, uint32_t low, uint32_t start)
{
    timer0_wifi_pti_high = high;
    timer0_wifi_pti_low = low;

    interrupt_set_wrapper(0u, 32u, 4u, 1u);
    interrupt_handler_set_wrapper(4u, t0_toggle_force_wifi_v2, NULL);
    t0_start_toggle(start);
    return interrupt_on_wrapper(4u);
}
