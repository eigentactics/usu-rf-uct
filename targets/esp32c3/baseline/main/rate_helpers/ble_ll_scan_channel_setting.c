/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint8_t scan_chan_tab[];

uint32_t ble_ll_scan_channel_setting(uint32_t channel)
{
    uint32_t (*get_settings)(uint32_t) =
        (uint32_t (*)(uint32_t))r_ip_funcs_p[581];
    uint32_t settings = get_settings(channel);
    uint32_t offset = channel - 37u;
    uint16_t value = 0;

    if ((uint16_t)offset <= 2u)
        value = *(const uint8_t *)((uintptr_t)scan_chan_tab + offset);

    *(volatile uint16_t *)((uintptr_t)settings + 24u) = value;
    return settings;
}
