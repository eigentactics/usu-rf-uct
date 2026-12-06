/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern uint8_t *ieee80211_regdomain_get_country(void);

int wifi_get_country(void *arg)
{
    const unsigned char *p = (const unsigned char *)arg + 12;
    const uintptr_t addr = (uintptr_t)p[0]
                         | ((uintptr_t)p[1] << 8)
                         | ((uintptr_t)p[2] << 16)
                         | ((uintptr_t)p[3] << 24);
    unsigned char *out = (unsigned char *)addr;
    const uint8_t *country = ieee80211_regdomain_get_country();

    if (out == NULL)
        return ESP_ERR_INVALID_ARG;

    memcpy(out, country, 12);

    const unsigned char env = out[2];
    if (env != 0x20 && env != 0x49 && env != 0x4f && env != 0x58)
        out[2] = 0x20;

    return 0;
}
