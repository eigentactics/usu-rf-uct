/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "core/wifi_menuconfig.h"

int wifi_nvs_commit(void)
{
    if (g_wifi_menuconfig.nvs_enable == 0 ||
        g_ic.storage != 0)
        return 0;

    const struct wifi_nvs *nvs = g_wifi_nvs;
    if (nvs == 0)
        return -1;

    uint32_t handle = nvs->nvs_handle;
    if (handle == 0)
        return -1;

    return g_osi_funcs_p->_nvs_commit(handle);
}
