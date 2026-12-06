/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "core/wifi_menuconfig.h"

uint32_t sta_is_bss_max_idle_enabled(void)
{
    uint32_t config = (uint32_t)g_wifi_menuconfig.feature_caps;
    return (config >> 8) & UINT32_C(1); /* WIFI_MENUCONFIG_BSS_MAX_IDLE */
}
