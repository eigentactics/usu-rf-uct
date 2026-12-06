/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *g_wifi_nvs;

int scan_parse_owe_opclass_chan(const uint8_t *ie, uint8_t *opclass,
                               uint8_t *channel)
{
    if (g_wifi_nvs[1045] == 0 || ie == 0)
        return 0;

    int length = ie[1];
    if (length <= 10)
        return 0;

    int ssid_length = ie[12];
    if (length <= ssid_length + 10)
        return 0;

    int remaining = length - ssid_length - 11;
    if (remaining == 1)
        return 0;

    uint8_t parsed_opclass = 0;
    uint8_t parsed_channel = 0;
    if (remaining == 2) {
        parsed_opclass = ie[13 + ssid_length];
        parsed_channel = ie[14 + ssid_length];
    }

    *opclass = parsed_opclass;
    *channel = parsed_channel;
    return 1;
}
