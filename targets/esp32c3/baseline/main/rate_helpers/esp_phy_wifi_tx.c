/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t esp_tx_func(uint32_t *args, uint32_t count);

uint32_t esp_phy_wifi_tx(uint32_t a0, uint32_t a1, uint32_t a2,
                         uint32_t a3, uint32_t a4, uint32_t a5)
{
    uint32_t args[6] = {a0, a1, a2, a3, a4, a5};
    return esp_tx_func(args, 6);
}
