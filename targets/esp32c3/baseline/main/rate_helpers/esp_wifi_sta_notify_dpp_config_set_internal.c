/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

void esp_wifi_sta_notify_dpp_config_set_internal(uint8_t configured)
{
    g_ic.sta_dpp_configured = configured;
    wifi_log(1u, 4u, 4u, "DPP credentials %s",
             configured ? "configured" : "cleared");
}
