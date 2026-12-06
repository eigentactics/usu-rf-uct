/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "core/wifi_menuconfig.h"

extern int wifi_nvs_cfg_init(void);
extern int wifi_nvs_load(int);
extern void wifi_nvs_deinit(void);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

int wifi_nvs_init(void)
{
    int rc = wifi_nvs_cfg_init();
    if (rc != 0)
        goto fail;

    if (g_wifi_menuconfig.nvs_enable != 0) {
        rc = g_osi_funcs_p->_nvs_open("nvs.net80211", 1,
                                      &g_wifi_nvs->nvs_handle);
        if (rc != 0) {
            wifi_log(1u, 258u, 2u, "wifi osi_nvs_open fail ret=%d\n", rc);
            goto fail;
        }
    }

    rc = wifi_nvs_load(0);
    if (rc == 0)
        return rc;

fail:
    wifi_log(1u, 1u, 1u, "init nvs: failed, ret=%x", rc);
    wifi_nvs_deinit();
    return rc;
}
