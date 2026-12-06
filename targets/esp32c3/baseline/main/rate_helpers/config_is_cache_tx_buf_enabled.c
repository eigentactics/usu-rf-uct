/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "core/wifi_menuconfig.h"

int config_is_cache_tx_buf_enabled(void)
{
    uint32_t config = (uint32_t)g_wifi_menuconfig.feature_caps;
    return (int)((config >> 1) & 1u); /* WIFI_MENUCONFIG_CACHE_TX_BUF */
}
