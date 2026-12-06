/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <limits.h>
#include <stdint.h>

extern int wifi_get_macaddr(uint8_t, uint8_t *);

int esp_wifi_get_macaddr_internal(uint8_t interface, uint8_t *mac)
{
    int result = wifi_get_macaddr(interface, mac);

    /* Match RV32 wrapping subtraction without signed overflow in C. */
    return result == INT_MIN ? INT_MAX : result - 1;
}
