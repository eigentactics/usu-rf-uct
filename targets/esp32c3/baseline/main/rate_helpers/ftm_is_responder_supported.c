/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "core/wifi_menuconfig.h"

extern uint8_t *g_wifi_nvs;

int ftm_is_responder_supported(void)
{
    if ((g_wifi_menuconfig.feature_caps & WIFI_MENUCONFIG_FTM_RESPONDER) == 0)
        return 0;

    return g_wifi_nvs[1024] != 0;
}
