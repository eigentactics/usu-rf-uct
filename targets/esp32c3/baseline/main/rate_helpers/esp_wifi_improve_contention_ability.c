/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_wifi_improve_contention_ability;

int esp_wifi_improve_contention_ability(uint8_t enabled)
{
    g_wifi_improve_contention_ability = enabled;
    return 0;
}
