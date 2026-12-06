/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "core/wifi_menuconfig.h"

int ftm_is_supported(void)
{
    return (g_wifi_menuconfig.feature_caps &
            (WIFI_MENUCONFIG_FTM_INITIATOR | WIFI_MENUCONFIG_FTM_RESPONDER)) != 0;
}
