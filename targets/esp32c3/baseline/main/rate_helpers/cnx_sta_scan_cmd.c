/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/scan.h"
#include "net80211/vap.h"

extern uint8_t cnx_sta_scan_cmd_ic[] __asm__("g_ic");
extern uint8_t cnx_sta_scan_cmd_scan_struct[] __asm__("gScanStruct");
extern uint8_t *cnx_sta_scan_cmd_nvs __asm__("g_wifi_nvs");

extern void wifi_log(int, int, int, const char *, ...);
extern void scan_cancel(void);
extern void scan_remove_probe_ssid(uint32_t);
extern void scan_add_probe_ssid(uint32_t, void *, uint32_t, uint32_t);
extern void scan_add_bssid(const uint8_t *);
extern void scan_remove_bssid(void);
extern int chm_check_channel_is_valid(uint8_t);
extern void scan_set_desChan(uint8_t);
extern int scan_bitmap_to_channel_list(uint16_t, uint32_t);
extern void scan_set_current_scan_times(void *, uint8_t);
extern uint8_t scan_prefer_chan(void *);
extern int ieee80211_regdomain_chan_in_range(uint8_t);
extern uint8_t ieee80211_regdomain_min_chan(uint32_t);
extern void scan_build_chan_list(uint32_t, uint32_t);
extern int scan_start(uint32_t, uint32_t, void *, void *);

/* Retain the external memcpy call for the scan-time block. */
extern void *scan_cmd_memcpy(void *, const void *, size_t) __asm__("memcpy");

static uint32_t scan_cmd_read32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static uint16_t scan_cmd_read16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint8_t *scan_cmd_read_ptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)scan_cmd_read32(p);
}

static void scan_cmd_build_default_list(void *ssid)
{
    uint8_t channel = scan_prefer_chan(ssid);

    if (ieee80211_regdomain_chan_in_range(channel) == 0 &&
        (scan_cmd_read32(cnx_sta_scan_cmd_nvs +
                         offsetof(struct wifi_nvs, band_mode)) & 1u) != 0) {
        channel = ieee80211_regdomain_min_chan(1);
    }

    scan_build_chan_list(0x20000u, channel);
}

int cnx_sta_scan_cmd(uint8_t *config, void *arg2, void *arg3)
{
    uint8_t *sta = scan_cmd_read_ptr(
        cnx_sta_scan_cmd_ic + offsetof(struct ieee80211com, sta_vif));
    uint8_t *scan;
    uint8_t *ssid;
    const uint8_t *bssid;
    uint8_t channel;
    uint32_t flags = NET80211_SCAN_USER_FLAGS;
    uint32_t scan_type;
    struct wifi_scan_time times;

    if (sta == NULL) {
        wifi_log(1, 8, 1, "sta_scan: STA not exist!");
        return -1;
    }

    if (sta[offsetof(struct net80211_vap, connect_status)] ==
        NET80211_CONNECT_STATUS_CONNECTING) {
        wifi_log(1, 8, 2, "sta_scan: STA is connecting, scan are not allowed!");
        return 0x3006;
    }

    scan_cancel();
    cnx_sta_scan_cmd_scan_struct[
        offsetof(struct net80211_scan, just_scan)] = 1;
    scan_remove_probe_ssid(0);

    if (config == NULL) {
        scan_add_probe_ssid(1, NULL, 0, NET80211_SCAN_PROBE_ANY);
        scan_remove_bssid();
        scan = (uint8_t *)g_scan;
        scan[offsetof(struct net80211_scan, show_hidden)] = 0;
        scan[offsetof(struct net80211_scan, max_scan_ap_num)] = 0;
        scan[offsetof(struct net80211_scan, coex_background_scan)] = 0;
        wifi_log(1, 8, 4,
                 "sta_scan: default parameters, hidden=0, type=active, dur=<0,%d>",
                 WIFI_ACTIVE_SCAN_MAX_DEFAULT_TIME);
        scan_cmd_build_default_list(NULL);
        return scan_start(NET80211_SCAN_USER_FLAGS,
                          NET80211_SCAN_PRIORITY_USER, arg2, arg3);
    }

    ssid = scan_cmd_read_ptr(
        config + offsetof(struct wifi_scan_config, ssid));
    wifi_log(1, 8, 4,
             "ssid=%s, channel=%d, hidden=%d, type=%s, active=<%d,%d>, passive=%d",
             ssid != NULL ? (const char *)ssid : "",
             (unsigned)config[offsetof(struct wifi_scan_config, channel)],
             (unsigned)config[offsetof(struct wifi_scan_config, show_hidden)],
             scan_cmd_read32(config + offsetof(struct wifi_scan_config,
                                                scan_type)) != 0
                 ? "passive" : "active",
             (unsigned)scan_cmd_read32(
                 config + offsetof(struct wifi_scan_config, scan_time.active.min)),
             (unsigned)scan_cmd_read32(
                 config + offsetof(struct wifi_scan_config, scan_time.active.max)),
             (unsigned)scan_cmd_read32(
                 config + offsetof(struct wifi_scan_config, scan_time.passive)));
    wifi_log(1, 8, 4, "home_channel_dwell_time=%d",
             (unsigned)config[
                 offsetof(struct wifi_scan_config, home_chan_dwell_time)]);

    ssid = scan_cmd_read_ptr(
        config + offsetof(struct wifi_scan_config, ssid));
    if (ssid != NULL) {
        scan_add_probe_ssid(1, ssid, (uint8_t)strlen((const char *)ssid),
                            NET80211_SCAN_PROBE_SPECIFIC);
    } else {
        scan_add_probe_ssid(1, NULL, 0, NET80211_SCAN_PROBE_ANY);
    }

    bssid = scan_cmd_read_ptr(
        config + offsetof(struct wifi_scan_config, bssid));
    if (bssid != NULL) {
        wifi_log(1, 8, 4, "sta_scan: add bssid=%02x:%02x:%02x:%02x:%02x:%02x",
                 (unsigned)bssid[0], (unsigned)bssid[1],
                 (unsigned)bssid[2], (unsigned)bssid[3],
                 (unsigned)bssid[4], (unsigned)bssid[5]);
        scan_add_bssid(scan_cmd_read_ptr(
            config + offsetof(struct wifi_scan_config, bssid)));
    } else {
        scan_remove_bssid();
    }

    channel = config[offsetof(struct wifi_scan_config, channel)];
    if (channel != 0) {
        int valid = chm_check_channel_is_valid(channel);
        channel = config[offsetof(struct wifi_scan_config, channel)];
        if (valid != 0) {
            scan_set_desChan(channel);
            flags = NET80211_SCAN_T_DES_CHAN;
            goto channels_done;
        }

        if (channel != 0) {
            wifi_log(1, 8, 4, "Scan Bitmap & channel not set. Initiating all channel scan");
            goto channels_done;
        }
    }

    {
        uint16_t bitmap16 = scan_cmd_read16(
            config + offsetof(struct wifi_scan_config,
                              channel_bitmap.ghz_2_channels));
        uint32_t bitmap32 = scan_cmd_read32(
            config + offsetof(struct wifi_scan_config,
                              channel_bitmap.ghz_5_channels));

        if ((bitmap16 != 0 || bitmap32 != 0) &&
            scan_bitmap_to_channel_list(bitmap16, bitmap32) == 0) {
            flags = NET80211_SCAN_T_CHAN_BITMAP;
        }
    }

channels_done:
    scan = (uint8_t *)g_scan;
    scan[offsetof(struct net80211_scan, show_hidden)] =
        config[offsetof(struct wifi_scan_config, show_hidden)];
    scan[offsetof(struct net80211_scan, coex_background_scan)] =
        config[offsetof(struct wifi_scan_config, coex_background_scan)];
    scan[offsetof(struct net80211_scan, max_scan_ap_num)] =
        config[offsetof(struct wifi_scan_config, max_scan_ap_num)];

    if (scan_cmd_read32(cnx_sta_scan_cmd_ic +
                        offsetof(struct ieee80211com, mesh_enabled)) == 0 &&
        g_osi_funcs_p->_coex_status_get() != 0) {
        if (scan_cmd_read32(config + offsetof(struct wifi_scan_config,
                                              scan_type)) == 0) {
            if (scan_cmd_read32(
                    config + offsetof(struct wifi_scan_config,
                                      scan_time.active.min)) == 0) {
                uint32_t max_time = scan_cmd_read32(
                    config + offsetof(struct wifi_scan_config,
                                      scan_time.active.max));
                if (max_time == 0 ||
                    max_time == WIFI_ACTIVE_SCAN_MAX_DEFAULT_TIME)
                    goto set_times;
            }
            wifi_log(1, 8, 2, "Error! Should use default active scan time parameter for WiFi scan when Bluetooth is enabled!!!!!!\n");
        }

        if (scan_cmd_read32(config + offsetof(struct wifi_scan_config,
                                              scan_type)) == 1) {
            uint32_t passive_time = scan_cmd_read32(
                config + offsetof(struct wifi_scan_config, scan_time.passive));
            if (passive_time != 0 &&
                passive_time != WIFI_PASSIVE_SCAN_DEFAULT_TIME) {
                wifi_log(1, 8, 2,
                         "Error! Should use default passive scan time parameter for WiFi scan when Bluetooth is enabled!!!!!!\n");
            }
        }
    }

set_times:
    scan_cmd_memcpy(&times,
                    config + offsetof(struct wifi_scan_config, scan_time),
                    sizeof times);
    scan_set_current_scan_times(
        &times,
        config[offsetof(struct wifi_scan_config, home_chan_dwell_time)]);

    scan_type = scan_cmd_read32(
        config + offsetof(struct wifi_scan_config, scan_type));
    if (scan_type == WIFI_SCAN_TYPE_PASSIVE) {
        flags |= NET80211_SCAN_T_PASSIVE;
    } else if (scan_type != WIFI_SCAN_TYPE_ACTIVE) {
        wifi_log(1, 8, 2, "invalid type");
    }

    if ((flags & (NET80211_SCAN_T_DES_CHAN |
                  NET80211_SCAN_T_CHAN_BITMAP)) == 0)
        scan_cmd_build_default_list(scan_cmd_read_ptr(
            config + offsetof(struct wifi_scan_config, ssid)));

    return scan_start(flags, NET80211_SCAN_PRIORITY_USER, arg2, arg3);
}
