/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "core/misc_nvs.h"
#include "net80211/osi_funcs.h"

int misc_nvs_deinit(void)
{
    struct misc_nvs *nvs = g_misc_nvs;

    if (nvs != NULL) {
        if (g_wifi_menuconfig.nvs_enable != 0 && nvs->nvs_handle != 0) {
            g_osi_funcs_p->_nvs_close(nvs->nvs_handle);
            g_misc_nvs->nvs_handle = 0;
        }
        g_osi_funcs_p->_free(g_misc_nvs);
    }

    g_misc_nvs = NULL;
    g_misc_nvs_init = 0;
    return ESP_OK;
}
