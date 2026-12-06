/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t is_easy_fragment;

void esp_wifi_enable_easy_fragment(uint32_t value)
{
    is_easy_fragment = (uint8_t)value;
}
