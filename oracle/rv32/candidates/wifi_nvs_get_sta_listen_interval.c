/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t *g_wifi_nvs;

uint16_t wifi_nvs_get_sta_listen_interval(void)
{
    uint16_t interval;
    memcpy(&interval, g_wifi_nvs + 154, sizeof interval);
    return interval;
}
