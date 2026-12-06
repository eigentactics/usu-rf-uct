/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "core/wifi_menuconfig.h"

extern uint8_t s_wps_start;
extern uint8_t g_rmac_scan_saved;
extern uint8_t g_rmac_scan_saved_mac[6];
extern void (*g_rmac_original_scan_cb)(void *, uint32_t);

extern void wifi_log(int, int, int, const char *, ...);
extern void reset_cs_thres(void);
extern int ieee80211_espnow_get_init_flag(void);
extern int scan_cancel(void);
extern void wifi_get_rand_macaddr(uint8_t *);
extern void wifi_sta_change_mac_internal(const uint8_t *, int);
extern int ieee80211_sta_scan(void *, void *);
extern void scan_done_restore_mac_wrapper(void *, uint32_t);

/* The original reads these words a byte at a time. */
static inline uint32_t scan_load_le32(const void *src)
{
    const uint8_t *p = src;
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

/*
 * Request (esp_wifi_scan_start): arg.u8 set when no wifi_scan_config_t was
 * given, arg2 a scan-done callback (esp_wifi_scan_start leaves it 0), and the caller's wifi_scan_config_t
 * copied in from arg3 (+20) onwards.
 */
int wifi_scan_start_process(void *arg)
{
    struct wifi_ioctl_req *req = arg;
    uint8_t mode = g_wifi_nvs->opmode;
    uintptr_t callback = scan_load_le32(&req->arg2);
    uint8_t use_default_config = req->arg.u8;

    if ((mode & 0xfdu) != 1u) { /* not STA or APSTA */
        wifi_log(1, 11, 5, "currently not support AP scan");
        return -1;
    }

    uint8_t *config = use_default_config ? NULL : (uint8_t *)&req->arg3;
    const struct net80211_vap *sta =
        (const struct net80211_vap *)(uintptr_t)scan_load_le32(&g_ic.sta_vif);
    bool sta_allows_random_mac = sta != NULL
                              && scan_load_le32(&sta->state) == NET80211_S_INIT
                              && sta->connect_status != 1;
    /* Random-MAC scans need wifi_scan_config_t.scan_type (+12) == WIFI_SCAN_TYPE_ACTIVE. */
    bool scan_allows_random_mac = use_default_config != 0
                               || (config != NULL && scan_load_le32(config + 12) == 0);

    reset_cs_thres();
    wifi_log(1, 4, 4, "Start wifi scan");

    int result;
    if (scan_allows_random_mac
        && g_wifi_menuconfig.privacy_enhancements != 0
        && scan_load_le32(&g_ic.mesh_enabled) == 0
        && sta_allows_random_mac
        && s_wps_start == 0
        && ieee80211_espnow_get_init_flag() == 0) {
        uint8_t random_mac[6];

        if (g_rmac_scan_saved != 0) {
            wifi_log(1, 8, 4, "Cancelling previous scan to apply new random MAC");
            scan_cancel();
        }

        memcpy(g_rmac_scan_saved_mac, g_ic.sta_mac, 6);
        g_rmac_scan_saved = 1;
        wifi_get_rand_macaddr(random_mac);
        wifi_sta_change_mac_internal(random_mac, 0);
        wifi_log(1, 4, 4, "Scan using random MAC %02x:%02x:%02x:%02x:%02x:%02x",
                 (unsigned)random_mac[0], (unsigned)random_mac[1],
                 (unsigned)random_mac[2], (unsigned)random_mac[3],
                 (unsigned)random_mac[4], (unsigned)random_mac[5]);

        result = ieee80211_sta_scan(
            config, callback ? (void *)scan_done_restore_mac_wrapper : NULL);
        if (result == 0) {
            g_rmac_original_scan_cb = (void (*)(void *, uint32_t))callback;
        } else {
            wifi_log(1, 8, 2, "Scan failed to start (ret=%d), restoring MAC", result);
            wifi_sta_change_mac_internal(g_rmac_scan_saved_mac, 0);
            g_rmac_scan_saved = 0;
            g_rmac_original_scan_cb = NULL;
        }
    } else {
        result = ieee80211_sta_scan(config, (void *)callback);
    }

    if (scan_load_le32(&g_ic.mesh_enabled) != 0)
        return result != 0 ? -1 : 0;

    return result;
}
