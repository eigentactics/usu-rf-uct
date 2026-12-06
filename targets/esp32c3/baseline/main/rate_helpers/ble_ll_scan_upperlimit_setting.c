/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t ble_ll_scan_upperlimit_setting(uint32_t value)
{
    if ((uint16_t)(value - 1u) > 255u)
        return 18u;

    typedef uint8_t *(*get_settings_fn)(uint32_t);
    get_settings_fn get_settings = (get_settings_fn)r_ip_funcs_p[581];
    uint8_t *settings = get_settings(value);

    *(volatile uint16_t *)(settings + 32) = (uint16_t)value;
    return 0u;
}
