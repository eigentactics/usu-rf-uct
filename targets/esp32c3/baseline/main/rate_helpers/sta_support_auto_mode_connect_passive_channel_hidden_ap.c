/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "core/wifi_menuconfig.h"

uint32_t sta_support_auto_mode_connect_passive_channel_hidden_ap(void)
{
    uint32_t config = (uint32_t)g_wifi_menuconfig.feature_caps;
    return (config >> 9) & 1u; /* WIFI_MENUCONFIG_PASSIVE_HIDDEN_AP */
}
