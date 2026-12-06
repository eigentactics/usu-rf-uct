/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"
#include "core/wifi_menuconfig.h"

extern uint8_t s_rmac_was_enabled;
extern void wifi_log(int, int, int, const char *, ...);
extern int wifi_nvs_init(void);
extern int wifi_lmac_init(const struct wifi_init_config *);
extern int wifi_hmac_init(void);
extern int wifi_crypto_init(void *);
extern int wifi_deinit(void);
extern void wifi_sta_set_random_macaddr(void);
extern int wifi_sta_restore_default_mac(void);
extern void wifi_set_rmac_timer(uint32_t);

int wifi_init_process(void *arg)
{
    struct wifi_init_config *cfg;
    int nvs_enable;
    const uint16_t initial_value = 1024;
    int rc;
    memcpy(&cfg, (const uint8_t *)arg + 12, sizeof cfg);
    if (cfg == NULL) {
        wifi_log(1, 1, 2, "wifi init: invalid config");
        return ESP_ERR_INVALID_ARG;
    }
    memset(&g_ic, 0, sizeof g_ic);
    g_ic.ic_ready = 1;
    g_ic.beacon_update_pending = 1;
    nvs_enable = cfg->nvs_enable;
    g_ic.hmac_stopped = 1;
    g_ic.sta_security.reset_nvs_pmk = 1;
    g_ic.storage = (uint8_t)(nvs_enable == 0); /* WIFI_STORAGE_RAM */
    memcpy(&g_ic.spp_attr[0], &initial_value, sizeof initial_value);
    g_osi_funcs_p->_read_mac(g_ic.sta_mac, 0); /* ESP_MAC_WIFI_STA */
    g_osi_funcs_p->_read_mac(g_ic.ap_mac, 1);  /* ESP_MAC_WIFI_SOFTAP */
    rc = wifi_nvs_init();
    if (rc != 0)
        goto fail;
    rc = wifi_lmac_init(cfg);
    if (rc != 0)
        goto fail;
    rc = wifi_hmac_init();
    if (rc != 0)
        goto fail;
    rc = wifi_crypto_init(cfg);
    if (rc != 0)
        goto fail;
    if (cfg->privacy_enhancements != 0) {
        uint8_t interval;
        wifi_sta_set_random_macaddr();
        interval = cfg->rmac_auto_reset_int;
        if (interval == 0 || interval > 24) {
            wifi_log(1, 1, 2, "Invalid rmac_auto_reset_int=%d, using default 12 hours", (int)interval);
            interval = 12;
        }
        wifi_set_rmac_timer(interval);
        g_wifi_menuconfig.privacy_enhancements = cfg->privacy_enhancements;
        g_wifi_menuconfig.rmac_auto_reset_int = interval;
        s_rmac_was_enabled = 1;
    } else {
        uint8_t enabled;
        if (s_rmac_was_enabled != 0)
            (void)wifi_sta_restore_default_mac();
        wifi_set_rmac_timer(0);
        enabled = cfg->privacy_enhancements;
        g_wifi_menuconfig.rmac_auto_reset_int = 0;
        s_rmac_was_enabled = 0;
        g_wifi_menuconfig.privacy_enhancements = enabled;
        g_ic.rmac_reset_pending = 0;
    }
    g_ic.init_state = 1;
    return 0;
fail:
    (void)wifi_deinit();
    return rc;
}
