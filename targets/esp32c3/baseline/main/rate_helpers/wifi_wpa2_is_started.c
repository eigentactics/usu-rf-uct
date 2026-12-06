/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_wpa2_start;

uint8_t wifi_wpa2_is_started(void)
{
    return s_wpa2_start;
}
