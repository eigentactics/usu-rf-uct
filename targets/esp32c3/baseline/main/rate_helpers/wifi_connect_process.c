/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "net80211/wifi_defs.h"
#include "core/wifi_menuconfig.h"
#include "net80211/config.h"
#include "net80211/ic.h"
#include "net80211/nvs.h"

/*
 * g_ic and *g_wifi_nvs as bytes: this body reads multi-byte fields bytewise.
 * IC(), NVS() and SAVED_AP() name the offsets (net80211/ic.h, nvs.h, config.h).
 */
extern uint8_t g_ic_bytes[] __asm__("g_ic");
extern uint8_t *g_wifi_nvs_bytes __asm__("g_wifi_nvs");

#define IC(f)       (g_ic_bytes + offsetof(struct ieee80211com, f))
#define NVS(p, f)   ((p) + offsetof(struct wifi_nvs, f))
#define SAVED_AP(p, n) (NVS(p, sta_apinfo) + sizeof(struct wifi_nvs_saved_ap) * (n))
extern uint8_t s_wps_start;
extern uint8_t g_rmac_scan_saved;

extern void wifi_log(int, int, int, const char *, ...);
extern int ieee80211_espnow_get_init_flag(void);
extern void wifi_check_and_handle_rmac_timer_pending(void);
extern uint8_t *wifi_nvs_get(void);
extern int is_valid_sta_mac(const uint8_t *);
extern void wifi_get_rand_macaddr(uint8_t *);
extern void wifi_sta_change_mac_internal(const uint8_t *, int);
extern void wifi_sta_set_random_macaddr(void);
extern void wifi_set_rmac_timer(uint32_t);
extern int ieee80211_sta_connect(void);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

#define MAC_FMT "%02x:%02x:%02x:%02x:%02x:%02x"
#define MAC_ARGS(p) \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2], \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

int wifi_connect_process(void)
{
    uint8_t *const config = g_wifi_nvs_bytes;
    const unsigned mode = *NVS(config, opmode);
    uint8_t *nvs;
    uint8_t *saved_mac;
    uint32_t len_bits;
    int32_t len;
    unsigned slot;
    uint8_t mac[6];

    /* neither WIFI_MODE_STA nor WIFI_MODE_APSTA (1 and 3 differ in bit 1) */
    if ((mode & 0xfdu) != WIFI_MODE_STA) {
        wifi_log(1, 6, 4, "not in right mode, opmode=%d sniffer=%d",
                 mode, (unsigned)*IC(promiscuous));
        return ESP_ERR_WIFI_MODE;
    }

    if (g_wifi_menuconfig.privacy_enhancements == 0 ||
        load_le32(IC(mesh_enabled)) != 0 ||
        s_wps_start != 0)
        goto connect;

    if (ieee80211_espnow_get_init_flag() != 0) {
        wifi_log(1, 4, 2, "ESP-NOW active, disabling random MAC to preserve peer communication");
        goto connect;
    }

    wifi_check_and_handle_rmac_timer_pending();
    if (g_rmac_scan_saved != 0) {
        wifi_log(1, 4, 4, "Clearing scan MAC state before connect (connect takes priority)");
        g_rmac_scan_saved = 0;
    }

    len_bits = load_le32(NVS(config, sta_ssid));
    if (len_bits + 1u <= 1u)
        goto fallback;

    nvs = wifi_nvs_get();
    if (g_wifi_menuconfig.privacy_enhancements == 0 || load_le32(IC(mesh_enabled)) != 0)
        goto fallback;

    len_bits = load_le32(NVS(config, sta_ssid));
    len = (int32_t)len_bits;
    if (len == 0 || len > 32)
        goto fallback;

    for (slot = 0; slot < WIFI_NVS_SAVED_AP_NUM; ++slot) {
        const uint8_t *entry = SAVED_AP(nvs, slot);
        if (load_le32(entry) == len_bits && len > 0 &&
            memcmp(entry + offsetof(struct wifi_nvs_saved_ap, ssid.ssid),
                   NVS(config, sta_ssid) + offsetof(struct wifi_nvs_ssid, ssid),
                   (size_t)len) == 0)
            break;
    }

    if (slot == WIFI_NVS_SAVED_AP_NUM) {
        wifi_log(1, 4, 2, "SSID not in save_ap_info (set_config not called?), searching for empty slot");
        for (slot = 0; slot < WIFI_NVS_SAVED_AP_NUM; ++slot) {
            if (load_le32(SAVED_AP(nvs, slot)) == 0)
                break;
        }
        if (slot == WIFI_NVS_SAVED_AP_NUM) {
            wifi_log(1, 4, 1, "Cannot allocate rmac: cache full and SSID not in save_ap_info");
            goto fallback;
        }
    }

    saved_mac = IC(rmac_cache_mac) + 6 * slot;
    if (g_ic_bytes[offsetof(struct ieee80211com, rmac_cache_valid) + slot] != 0 && is_valid_sta_mac(saved_mac) != 0) {
        memcpy(mac, saved_mac, sizeof mac);
        wifi_log(1, 4, 4, "Reusing rmac for SSID at slot %d: " MAC_FMT,
                 slot, MAC_ARGS(mac));
    } else {
        int saved = 0;

        wifi_get_rand_macaddr(mac);
        nvs = wifi_nvs_get();
        len = (int32_t)load_le32(NVS(config, sta_ssid));
        if (len != 0 && len <= 32 && is_valid_sta_mac(mac) != 0) {
            memcpy(SAVED_AP(nvs, slot), NVS(config, sta_ssid), sizeof(struct wifi_nvs_ssid));
            memcpy(saved_mac, mac, sizeof mac);
            g_ic_bytes[offsetof(struct ieee80211com, rmac_cache_valid) + slot] = 1;
            saved = 1;
            wifi_log(1, 4, 4, "Stored MAC " MAC_FMT " for SSID (index %d)",
                     MAC_ARGS(mac), slot);
        }

        wifi_log(1, 4, 4, "Created new rmac for SSID at slot %d: " MAC_FMT,
                 slot, MAC_ARGS(mac));
        if (!saved)
            goto fallback;
    }

    wifi_sta_change_mac_internal(mac, 0);
    wifi_log(1, 4, 3, "Using per-SSID MAC [idx:%d]: " MAC_FMT,
             slot, MAC_ARGS(mac));
    NVS(wifi_nvs_get(), sta_apsw)[1] = (uint8_t)slot;
    goto arm_timer;

fallback:
    wifi_sta_set_random_macaddr();
    wifi_log(1, 4, 3, "Using fallback random MAC: " MAC_FMT, MAC_ARGS(IC(sta_mac)));

arm_timer:
    wifi_set_rmac_timer(g_wifi_menuconfig.rmac_auto_reset_int);

connect:
    wifi_log(1, 4, 4, "Start wifi connect");
    return ieee80211_sta_connect();
}

#undef SAVED_AP
#undef NVS
#undef IC
#undef MAC_ARGS
#undef MAC_FMT
