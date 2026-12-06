/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int s_wifi_init_state;
extern int wifi_api_lock(void);
extern int wifi_api_unlock(void);
extern void wifi_log(int, int, int, const char *, ...);
extern int wifi_deinit_process(void *);
extern void wifi_deinit_in_caller_task(void);
extern void wdev_funcs_deinit(void);
extern void pm_funcs_deinit(void);
extern void net80211_funcs_deinit(void);

int esp_wifi_deinit_internal(void)
{
    int result = wifi_api_lock();
    if (result != 0)
        return result;

    if (g_ic.init_state > 1) {
        (void)wifi_api_unlock();
        wifi_log(1, 3, 1, "wifi deinit internal: wifi not stop");
        return ESP_ERR_WIFI_NOT_STOPPED;
    }

    switch (s_wifi_init_state) {
    case WIFI_INIT_STATE_DEINITED:
        (void)wifi_api_unlock();
        return ESP_ERR_WIFI_NOT_INIT;
    case WIFI_INIT_STATE_INITING:
        (void)wifi_api_unlock();
        wifi_log(1, 2, 2, "deinit: init is in progress");
        return ESP_ERR_WIFI_INIT_STATE;
    case WIFI_INIT_STATE_DEINITING:
        (void)wifi_api_unlock();
        wifi_log(1, 2, 2, "deinit: deinit is in progress");
        return ESP_ERR_WIFI_INIT_STATE;
    case WIFI_INIT_STATE_INITED:
        break;
    default:
        (void)wifi_api_unlock();
        return ESP_OK;
    }

    s_wifi_init_state = WIFI_INIT_STATE_DEINITING;
    (void)wifi_api_unlock();

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL) {
        result = ESP_ERR_NO_MEM;
    } else {
        req->handler = wifi_deinit_process;
        req->cmd = WIFI_IOCTL_DEINIT;
        result = ieee80211_ioctl(req);
    }

    if (result == ESP_OK) {
        wifi_deinit_in_caller_task();
        (void)wifi_api_lock();
        wdev_funcs_deinit();
        pm_funcs_deinit();
        net80211_funcs_deinit();
        s_wifi_init_state = WIFI_INIT_STATE_DEINITED;
    } else {
        (void)wifi_api_lock();
        s_wifi_init_state = WIFI_INIT_STATE_INITED;
    }

    (void)wifi_api_unlock();
    return result;
}
