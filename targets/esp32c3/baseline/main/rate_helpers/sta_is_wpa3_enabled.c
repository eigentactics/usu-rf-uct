/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/wpa_funcs.h"
#include "core/wifi_menuconfig.h"

/* WPA3-SAE needs both supplicant SAE hooks and CONFIG_FEATURE_WPA3_SAE_BIT. */
uint32_t sta_is_wpa3_enabled(void)
{
    const struct wpa_funcs *wpa = g_ic.wpa_cb;

    if (wpa->wpa3_build_sae_msg == NULL)
        return 0;
    if (wpa->wpa3_parse_sae_msg == NULL)
        return 0;

    return (uint32_t)g_wifi_menuconfig.feature_caps & WIFI_MENUCONFIG_WPA3_SAE;
}
