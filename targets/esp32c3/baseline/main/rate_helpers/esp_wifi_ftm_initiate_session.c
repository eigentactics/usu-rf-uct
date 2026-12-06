/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern int ftm_is_initiator_supported(void);
extern int ftm_validate_initiator_config(void *);
extern int wifi_ftm_start_initiator_process(void *);

/* Request: arg2 is the caller's wifi_ftm_initiator_cfg_t. */
int esp_wifi_ftm_initiate_session(void *config)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    if (g_ic.init_state <= 1)
        return ESP_ERR_WIFI_NOT_STARTED;

    if (config == NULL)
        return ESP_ERR_INVALID_ARG;

    if (g_wifi_nvs->opmode == WIFI_MODE_AP) {
        wifi_log(6, 2, 1, "FTM initiator needs Station mode!");
        return ESP_ERR_NOT_SUPPORTED;
    }

    if (!ftm_is_initiator_supported()) {
        wifi_log(6, 2, 1, "FTM Initiator mode not supported!");
        return ESP_ERR_NOT_SUPPORTED;
    }

    int result = ftm_validate_initiator_config(config);
    if (result != 0)
        return result;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_FTM_START_INITIATOR;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg2.ptr = config;
    req->handler = wifi_ftm_start_initiator_process;

    return ieee80211_ioctl(req);
}
