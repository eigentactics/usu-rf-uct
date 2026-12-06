/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "core/wifi_menuconfig.h"

uint32_t sta_is_11r_enabled(void)
{
    uint32_t config = (uint32_t)g_wifi_menuconfig.feature_caps;
    return (config >> 6) & UINT32_C(1); /* WIFI_MENUCONFIG_11R */
}
