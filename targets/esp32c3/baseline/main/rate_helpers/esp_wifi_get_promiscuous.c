/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

extern int wifi_init_completed(void);

int esp_wifi_get_promiscuous(uint8_t *enabled)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (!enabled)
        return 0x102;

    *enabled = (g_ic.promiscuous == 1);
    return 0;
}
