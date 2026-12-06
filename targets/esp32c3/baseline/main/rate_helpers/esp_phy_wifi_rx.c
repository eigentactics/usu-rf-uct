/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t esp_rx_func(uint32_t *args, uint32_t second);

uint32_t esp_phy_wifi_rx(uint32_t first, uint32_t second)
{
    uint32_t args[2] = { first, second };

    /* The original passes &args[0] in a0 and leaves a1 unchanged. */
    return esp_rx_func(args, second);
}
