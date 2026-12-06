/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_log_mod_process(void *);

/*
 * Request: arg.bytes[0] wifi_log_module_t, [1] WIFI_LOG_SUBMODULE_* mask,
 * [2] enable (esp_private/wifi.h).
 */
int esp_wifi_internal_set_log_mod(uint32_t mod, uint32_t submod, uint8_t enable)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SET_LOG_MOD;
    req->arg.bytes[0] = (uint8_t)mod;
    req->arg.bytes[1] = (uint8_t)submod;
    req->arg.bytes[2] = enable;
    req->handler = wifi_set_log_mod_process;

    return ieee80211_ioctl(req);
}
