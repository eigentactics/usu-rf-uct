/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "core/wifi_menuconfig.h"

extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_set_rmac_timer(uint32_t);

void wifi_check_and_handle_rmac_timer_pending(void)
{
    if (g_ic.rmac_reset_pending == 0)
        return;
    wifi_log(1, 4, 4, "Handling deferred RMAC timer reset, invalidating all cached per-SSID MACs");
    uint32_t timer_value = g_wifi_menuconfig.rmac_auto_reset_int;
    for (unsigned i = 0; i < 5; ++i)
        g_ic.rmac_cache_valid[i] = 0;
    wifi_set_rmac_timer(timer_value);
    g_ic.rmac_reset_pending = 0;
}
