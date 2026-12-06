/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "core/wifi_menuconfig.h"

void wifi_nvs_deinit(void)
{
    if (g_wifi_nvs_cfg != 0) {
        if (g_wifi_menuconfig.nvs_enable != 0) {
            uint32_t handle = g_wifi_nvs->nvs_handle;

            if (handle != 0) {
                g_osi_funcs_p->_nvs_close(handle);
                g_wifi_nvs->nvs_handle = 0;
            }
        }

        g_osi_funcs_p->_free(g_wifi_nvs_cfg);
    }

    g_wifi_nvs_cfg = 0;
}
