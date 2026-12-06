/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_gpio_debug(uint32_t, uint32_t);
extern int ieee80211_output_do(uint32_t, void *, uint32_t, uint32_t, void *);

int esp_wifi_internal_tx_by_ref(uint8_t interface, void *buffer,
                               uint16_t length, void *reference)
{
    wifi_gpio_debug(8u, 2u);
    return ieee80211_output_do(interface, buffer, length, 0u, reference);
}
