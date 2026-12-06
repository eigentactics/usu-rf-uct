/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_wifi_stop_in_progress;

uint8_t wifi_is_stop_in_progress(void)
{
    return s_wifi_stop_in_progress;
}
