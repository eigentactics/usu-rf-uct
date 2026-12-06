/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mac_filter_en;

void mac_filter_enable(uint32_t enable)
{
    mac_filter_en = (uint8_t)enable;
}
