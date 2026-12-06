/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * g_wifi_menuconfig: the 104-byte, 8-aligned copy of wifi_init_config_t that
 * libnet80211.a(ieee80211_ioctl.o) keeps after esp_wifi_init().
 *
 * wifi_menuconfig_init() zeroes it and copies each field from the caller's
 * wifi_init_config_t (esp_wifi.h). Every field below names the config field
 * it is copied from, with that field's config offset, and keeps its ESP-IDF
 * name and type. Fields not filled by wifi_menuconfig_init() name the writer
 * that sets them. The 8-byte alignment (nm, ieee80211_ioctl.o .bss) is the
 * uint64_t feature_caps.
 */
#ifndef CORE_WIFI_MENUCONFIG_H
#define CORE_WIFI_MENUCONFIG_H

#include <stddef.h>
#include <stdint.h>

/* wifi_init_config_t.feature_caps bits (esp_wifi.h CONFIG_FEATURE_*_BIT). */
#define WIFI_MENUCONFIG_WPA3_SAE (1u << 0)
#define WIFI_MENUCONFIG_CACHE_TX_BUF (1u << 1)
#define WIFI_MENUCONFIG_FTM_INITIATOR (1u << 2)
#define WIFI_MENUCONFIG_FTM_RESPONDER (1u << 3)
#define WIFI_MENUCONFIG_GCMP (1u << 4)
#define WIFI_MENUCONFIG_GMAC (1u << 5)
#define WIFI_MENUCONFIG_11R (1u << 6)
#define WIFI_MENUCONFIG_WIFI_ENT (1u << 7)
#define WIFI_MENUCONFIG_BSS_MAX_IDLE (1u << 8)
#define WIFI_MENUCONFIG_PASSIVE_HIDDEN_AP (1u << 9)
#define WIFI_MENUCONFIG_OWE_SOFTAP (1u << 10)
#define WIFI_MENUCONFIG_WPA3_OWE_STA (1u << 11)

struct wifi_menuconfig {
    int static_rx_buf_num;      /* config +56 */
    int dynamic_rx_buf_num;     /* config +60 */
    int tx_buf_type;            /* config +64: 0 static, 1 dynamic */
    int static_tx_buf_num;      /* config +68 */
    int dynamic_tx_buf_num;     /* config +72 */
    int cache_tx_buf_num;       /* config +84 */
    int csi_enable;             /* config +88 */
    int ampdu_rx_enable;        /* config +92 */
    int ampdu_tx_enable;        /* config +96 */
    uint32_t nvs_enable;        /* config +104, stored as != 0 */
    uint32_t nano_enable;       /* config +108, stored as != 0 */
    int tx_ba_win;              /* esp_wifi_internal_set_baw() "tx_ba_win=%d" */
    int rx_ba_win;              /* config +112; esp_wifi_internal_set_baw() "rx_ba_win=%d" */
    int wifi_task_core_id;      /* config +116 */
    int beacon_max_len;         /* config +120 */
    int mgmt_sbuf_num;          /* config +124 */
    uint64_t feature_caps;      /* config +128, WIFI_MENUCONFIG_* bits */
    uint8_t sta_disconnected_pm; /* config +136 (bool) */
    uint8_t reserved_73[3];
    int amsdu_tx_enable;        /* config +100 */
    int espnow_max_encrypt_num; /* config +140 */
    int rx_mgmt_buf_type;       /* config +76: 0 static, 1 dynamic */
    int rx_mgmt_buf_num;        /* config +80 */
    int tx_hetb_queue_num;      /* config +144 */
    uint8_t dump_hesigb_enable; /* config +148 (bool); logs "Enable dump HE-SIGB" */
    uint8_t privacy_enhancements; /* config +149 (bool), set by wifi_init_process() */
    uint8_t rmac_auto_reset_int;  /* config +150 hours, set by wifi_init_process(); 0 when off */
    uint8_t reserved_99;
    int wifi_task_stack_size;   /* config +152 */
};

_Static_assert(offsetof(struct wifi_menuconfig, static_rx_buf_num) == 0, "static_rx_buf_num");
_Static_assert(offsetof(struct wifi_menuconfig, dynamic_rx_buf_num) == 4, "dynamic_rx_buf_num");
_Static_assert(offsetof(struct wifi_menuconfig, tx_buf_type) == 8, "tx_buf_type");
_Static_assert(offsetof(struct wifi_menuconfig, static_tx_buf_num) == 12, "static_tx_buf_num");
_Static_assert(offsetof(struct wifi_menuconfig, dynamic_tx_buf_num) == 16, "dynamic_tx_buf_num");
_Static_assert(offsetof(struct wifi_menuconfig, cache_tx_buf_num) == 20, "cache_tx_buf_num");
_Static_assert(offsetof(struct wifi_menuconfig, csi_enable) == 24, "csi_enable");
_Static_assert(offsetof(struct wifi_menuconfig, ampdu_rx_enable) == 28, "ampdu_rx_enable");
_Static_assert(offsetof(struct wifi_menuconfig, ampdu_tx_enable) == 32, "ampdu_tx_enable");
_Static_assert(offsetof(struct wifi_menuconfig, nvs_enable) == 36, "nvs_enable");
_Static_assert(offsetof(struct wifi_menuconfig, nano_enable) == 40, "nano_enable");
_Static_assert(offsetof(struct wifi_menuconfig, tx_ba_win) == 44, "tx_ba_win");
_Static_assert(offsetof(struct wifi_menuconfig, rx_ba_win) == 48, "rx_ba_win");
_Static_assert(offsetof(struct wifi_menuconfig, wifi_task_core_id) == 52, "wifi_task_core_id");
_Static_assert(offsetof(struct wifi_menuconfig, beacon_max_len) == 56, "beacon_max_len");
_Static_assert(offsetof(struct wifi_menuconfig, mgmt_sbuf_num) == 60, "mgmt_sbuf_num");
_Static_assert(offsetof(struct wifi_menuconfig, feature_caps) == 64, "feature_caps");
_Static_assert(offsetof(struct wifi_menuconfig, sta_disconnected_pm) == 72, "sta_disconnected_pm");
_Static_assert(offsetof(struct wifi_menuconfig, amsdu_tx_enable) == 76, "amsdu_tx_enable");
_Static_assert(offsetof(struct wifi_menuconfig, espnow_max_encrypt_num) == 80, "espnow_max_encrypt_num");
_Static_assert(offsetof(struct wifi_menuconfig, rx_mgmt_buf_type) == 84, "rx_mgmt_buf_type");
_Static_assert(offsetof(struct wifi_menuconfig, rx_mgmt_buf_num) == 88, "rx_mgmt_buf_num");
_Static_assert(offsetof(struct wifi_menuconfig, tx_hetb_queue_num) == 92, "tx_hetb_queue_num");
_Static_assert(offsetof(struct wifi_menuconfig, dump_hesigb_enable) == 96, "dump_hesigb_enable");
_Static_assert(offsetof(struct wifi_menuconfig, privacy_enhancements) == 97, "privacy_enhancements");
_Static_assert(offsetof(struct wifi_menuconfig, rmac_auto_reset_int) == 98, "rmac_auto_reset_int");
_Static_assert(offsetof(struct wifi_menuconfig, wifi_task_stack_size) == 100, "wifi_task_stack_size");
_Static_assert(sizeof(struct wifi_menuconfig) == 104, "retail g_wifi_menuconfig size");
_Static_assert(_Alignof(struct wifi_menuconfig) == 8, "retail g_wifi_menuconfig alignment");

extern struct wifi_menuconfig g_wifi_menuconfig;

/* wifi_init_config_t.magic (WIFI_INIT_CONFIG_MAGIC). */
#define WIFI_INIT_CONFIG_MAGIC 0x1F2F3F4F

/*
 * wifi_init_config_t (esp_wifi.h), the argument of esp_wifi_init() that
 * wifi_menuconfig_init() checks and copies. wpa_crypto_funcs_t is 52 bytes
 * (wifi_menuconfig_init() checks its size and version fields).
 */
struct wifi_init_config {
    void *osi_funcs;
    struct {
        uint32_t size;
        uint32_t version;
        uint8_t reserved_8[44];
    } wpa_crypto_funcs;
    int static_rx_buf_num;
    int dynamic_rx_buf_num;
    int tx_buf_type;
    int static_tx_buf_num;
    int dynamic_tx_buf_num;
    int rx_mgmt_buf_type;
    int rx_mgmt_buf_num;
    int cache_tx_buf_num;
    int csi_enable;
    int ampdu_rx_enable;
    int ampdu_tx_enable;
    int amsdu_tx_enable;
    int nvs_enable;
    int nano_enable;
    int rx_ba_win;
    int wifi_task_core_id;
    int beacon_max_len;
    int mgmt_sbuf_num;
    uint64_t feature_caps;
    uint8_t sta_disconnected_pm; /* bool */
    int espnow_max_encrypt_num;
    int tx_hetb_queue_num;
    uint8_t dump_hesigb_enable;  /* bool */
    uint8_t privacy_enhancements; /* bool */
    uint8_t rmac_auto_reset_int;
    int wifi_task_stack_size;
    int magic;
};

_Static_assert(offsetof(struct wifi_init_config, wpa_crypto_funcs) == 4, "wpa_crypto_funcs");
_Static_assert(sizeof(((struct wifi_init_config *)0)->wpa_crypto_funcs) == 52, "wpa_crypto_funcs_t size");
_Static_assert(offsetof(struct wifi_init_config, static_rx_buf_num) == 56, "static_rx_buf_num");
_Static_assert(offsetof(struct wifi_init_config, dynamic_rx_buf_num) == 60, "dynamic_rx_buf_num");
_Static_assert(offsetof(struct wifi_init_config, tx_buf_type) == 64, "tx_buf_type");
_Static_assert(offsetof(struct wifi_init_config, static_tx_buf_num) == 68, "static_tx_buf_num");
_Static_assert(offsetof(struct wifi_init_config, dynamic_tx_buf_num) == 72, "dynamic_tx_buf_num");
_Static_assert(offsetof(struct wifi_init_config, rx_mgmt_buf_type) == 76, "rx_mgmt_buf_type");
_Static_assert(offsetof(struct wifi_init_config, rx_mgmt_buf_num) == 80, "rx_mgmt_buf_num");
_Static_assert(offsetof(struct wifi_init_config, cache_tx_buf_num) == 84, "cache_tx_buf_num");
_Static_assert(offsetof(struct wifi_init_config, csi_enable) == 88, "csi_enable");
_Static_assert(offsetof(struct wifi_init_config, ampdu_rx_enable) == 92, "ampdu_rx_enable");
_Static_assert(offsetof(struct wifi_init_config, ampdu_tx_enable) == 96, "ampdu_tx_enable");
_Static_assert(offsetof(struct wifi_init_config, amsdu_tx_enable) == 100, "amsdu_tx_enable");
_Static_assert(offsetof(struct wifi_init_config, nvs_enable) == 104, "nvs_enable");
_Static_assert(offsetof(struct wifi_init_config, nano_enable) == 108, "nano_enable");
_Static_assert(offsetof(struct wifi_init_config, rx_ba_win) == 112, "rx_ba_win");
_Static_assert(offsetof(struct wifi_init_config, wifi_task_core_id) == 116, "wifi_task_core_id");
_Static_assert(offsetof(struct wifi_init_config, beacon_max_len) == 120, "beacon_max_len");
_Static_assert(offsetof(struct wifi_init_config, mgmt_sbuf_num) == 124, "mgmt_sbuf_num");
_Static_assert(offsetof(struct wifi_init_config, feature_caps) == 128, "feature_caps");
_Static_assert(offsetof(struct wifi_init_config, sta_disconnected_pm) == 136, "sta_disconnected_pm");
_Static_assert(offsetof(struct wifi_init_config, espnow_max_encrypt_num) == 140, "espnow_max_encrypt_num");
_Static_assert(offsetof(struct wifi_init_config, tx_hetb_queue_num) == 144, "tx_hetb_queue_num");
_Static_assert(offsetof(struct wifi_init_config, dump_hesigb_enable) == 148, "dump_hesigb_enable");
_Static_assert(offsetof(struct wifi_init_config, privacy_enhancements) == 149, "privacy_enhancements");
_Static_assert(offsetof(struct wifi_init_config, rmac_auto_reset_int) == 150, "rmac_auto_reset_int");
_Static_assert(offsetof(struct wifi_init_config, wifi_task_stack_size) == 152, "wifi_task_stack_size");
_Static_assert(offsetof(struct wifi_init_config, magic) == 156, "magic");
_Static_assert(sizeof(struct wifi_init_config) == 160, "wifi_init_config_t size");

#endif
