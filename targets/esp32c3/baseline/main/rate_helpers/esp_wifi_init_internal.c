/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int s_wifi_init_state;

extern int wifi_osi_funcs_register(void *);
extern int wifi_api_lock(void);
extern int wifi_api_unlock(void);
extern void wifi_log(int, int, int, const char *, ...);

extern int pm_funcs_init(void);
/* Takes wifi_init_config_t.feature_caps, a uint64_t passed in a0/a1. */
extern int wdev_funcs_init(uint32_t feature_caps_lo, uint32_t feature_caps_hi);
extern int net80211_funcs_init(void);
extern int wifi_init_in_caller_task(const void *);
extern int wifi_init_process(void *);

extern void wifi_deinit_in_caller_task(void);
extern void wdev_funcs_deinit(void);
extern void pm_funcs_deinit(void);
extern void net80211_funcs_deinit(void);

/* The two wifi_init_config_t fields read here (ESP-IDF v6.1.1 esp_wifi.h). */
struct wifi_init_config_head {
    void *osi_funcs;                /* +0 */
    uint8_t reserved_4[124];        /* wpa_crypto_funcs .. mgmt_sbuf_num */
    uint32_t feature_caps_lo;       /* +128: uint64_t feature_caps */
    uint32_t feature_caps_hi;
};

_Static_assert(offsetof(struct wifi_init_config_head, feature_caps_lo) == 128,
               "feature_caps");

/* Request: arg2 is the caller's wifi_init_config_t. */
int esp_wifi_init_internal(const void *config)
{
    const struct wifi_init_config_head *cfg = config;
    int result;
    int state;

    if (config == NULL) {
        puts("config is NULL");
        return ESP_ERR_INVALID_ARG;
    }

    result = wifi_osi_funcs_register(cfg->osi_funcs);
    if (result != 0)
        return result;

    result = wifi_api_lock();
    if (result != 0)
        return result;

    state = s_wifi_init_state;
    if (state != WIFI_INIT_STATE_DEINITED) {
        (void)wifi_api_unlock();
        if (state == WIFI_INIT_STATE_INITING) {
            wifi_log(1, 2, 2, "init: init is in progress");
            return ESP_ERR_WIFI_INIT_STATE;
        }
        if (state == WIFI_INIT_STATE_DEINITING) {
            wifi_log(1, 2, 2, "init: deinit is in progress");
            return ESP_ERR_WIFI_INIT_STATE;
        }
        return ESP_OK;
    }

    result = pm_funcs_init();
    if (result != 0)
        goto fail;

    result = wdev_funcs_init(cfg->feature_caps_lo, cfg->feature_caps_hi);
    if (result != 0)
        goto fail;

    result = net80211_funcs_init();
    if (result != 0)
        goto fail;

    s_wifi_init_state = WIFI_INIT_STATE_INITING;
    (void)wifi_api_unlock();

    result = wifi_init_in_caller_task(config);
    if (result != 0)
        goto fail;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL) {
        result = ESP_ERR_NO_MEM;
        goto fail;
    }

    req->cmd = WIFI_IOCTL_INIT;
    req->handler = wifi_init_process;
    req->arg.bytes[0] = 0;
    req->arg.bytes[1] = 0;
    req->arg.bytes[2] = 0;
    req->arg2.cptr = config;

    result = ieee80211_ioctl(req);
    if (result != 0)
        goto fail;

    (void)wifi_api_lock();
    s_wifi_init_state = WIFI_INIT_STATE_INITED;
    (void)wifi_api_unlock();
    return result;

fail:
    wifi_deinit_in_caller_task();
    (void)wifi_api_lock();
    wdev_funcs_deinit();
    pm_funcs_deinit();
    net80211_funcs_deinit();
    s_wifi_init_state = WIFI_INIT_STATE_DEINITED;
    (void)wifi_api_unlock();
    return result;
}
