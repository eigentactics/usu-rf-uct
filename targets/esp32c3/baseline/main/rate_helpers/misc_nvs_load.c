/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>
#include "core/misc_nvs.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(int, int, int, const char *, ...);

int misc_nvs_load(int reuse)
{
    if (reuse == 0) {
        g_misc_nvs = g_osi_funcs_p->_malloc_internal(sizeof *g_misc_nvs);
        if (g_misc_nvs == NULL) {
            wifi_log(1, 256, 2, "misc nvs f\n");
            return ESP_ERR_NO_MEM;
        }

        memset(g_misc_nvs, 0, sizeof *g_misc_nvs);

        if (g_wifi_menuconfig.nvs_enable != 0) {
            int result = g_osi_funcs_p->_nvs_open("misc", MISC_NVS_READWRITE,
                                                  &g_misc_nvs->nvs_handle);
            if (result != ESP_OK) {
                wifi_log(1, 256, 2, "wifi osi_nvs_open fail ret=%d\n", result);
                return result;
            }
        }
    }

    g_misc_nvs->wps_status = 0;
    return ESP_OK;
}
