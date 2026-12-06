/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

/* wifi_gpio_debug() is void; the original returns whatever it leaves in a0. */
extern uint32_t wifi_gpio_debug_raw(uint32_t, uint32_t)
    __asm__("wifi_gpio_debug");

uint32_t pm_set_state(uint32_t state)
{
    const uint32_t old_state = g_pm.state;
    uint32_t result = old_state;

    if (old_state != state) {
        (void)wifi_gpio_debug_raw(5u - old_state, 1u);
        result = wifi_gpio_debug_raw(5u - state, 0u);
    }

    g_pm.state = (uint8_t)state;
    return result;
}
