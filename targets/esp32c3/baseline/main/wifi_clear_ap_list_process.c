/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "rate_helpers/net80211/nvs.h"
#include "rate_helpers/net80211/wifi_defs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void clear_bss_queue(void);

int wifi_clear_ap_list_process(void)
{
    const unsigned mode = g_wifi_nvs->opmode;
    /* Ignore bit 1: both WIFI_MODE_STA and WIFI_MODE_APSTA take the clear path. */
    if ((mode & 0xfdu) != 1u) {
        wifi_log(1u, 7u, 4u, "not sta mode, return true\n");
        return ESP_ERR_WIFI_MODE;
    }
    wifi_log(1u, 4u, 4u, "Clear wifi bss info");
    clear_bss_queue();
    return 0;
}
