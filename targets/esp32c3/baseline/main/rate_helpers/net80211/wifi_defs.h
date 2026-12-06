/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Public ESP-IDF v6.1.1 constants used by the reconstructed net80211 code.
 *
 * The standalone RV32 verifiers compile a candidate with only the
 * rate_helpers directory on the include path, so the ESP-IDF headers are
 * not available there. The values below are copied from:
 *   components/esp_common/include/esp_err.h            (ESP_OK, ESP_ERR_*)
 *   components/esp_wifi/include/esp_wifi.h             (ESP_ERR_WIFI_*)
 *   components/esp_wifi/include/esp_wifi_types_generic.h (wifi_event_t)
 * The macro spellings match ESP-IDF so an identical redefinition is benign.
 */
#ifndef NET80211_WIFI_DEFS_H
#define NET80211_WIFI_DEFS_H

#include <stddef.h>
#include <stdint.h>

#define ESP_OK          0
#define ESP_FAIL        -1

#define ESP_ERR_NO_MEM              0x101
#define ESP_ERR_INVALID_ARG         0x102
#define ESP_ERR_INVALID_STATE       0x103
#define ESP_ERR_INVALID_SIZE        0x104
#define ESP_ERR_NOT_FOUND           0x105
#define ESP_ERR_NOT_SUPPORTED       0x106
#define ESP_ERR_TIMEOUT             0x107
#define ESP_ERR_INVALID_MAC         0x10B
#define ESP_ERR_NOT_ALLOWED         0x10D

#define ESP_ERR_WIFI_BASE              0x3000
#define ESP_ERR_WIFI_NOT_INIT          (ESP_ERR_WIFI_BASE + 1)
#define ESP_ERR_WIFI_NOT_STARTED       (ESP_ERR_WIFI_BASE + 2)
#define ESP_ERR_WIFI_NOT_STOPPED       (ESP_ERR_WIFI_BASE + 3)
#define ESP_ERR_WIFI_IF                (ESP_ERR_WIFI_BASE + 4)
#define ESP_ERR_WIFI_MODE              (ESP_ERR_WIFI_BASE + 5)
#define ESP_ERR_WIFI_STATE             (ESP_ERR_WIFI_BASE + 6)
#define ESP_ERR_WIFI_CONN              (ESP_ERR_WIFI_BASE + 7)
#define ESP_ERR_WIFI_NVS               (ESP_ERR_WIFI_BASE + 8)
#define ESP_ERR_WIFI_MAC               (ESP_ERR_WIFI_BASE + 9)
#define ESP_ERR_WIFI_SSID              (ESP_ERR_WIFI_BASE + 10)
#define ESP_ERR_WIFI_PASSWORD          (ESP_ERR_WIFI_BASE + 11)
#define ESP_ERR_WIFI_TIMEOUT           (ESP_ERR_WIFI_BASE + 12)
#define ESP_ERR_WIFI_WAKE_FAIL         (ESP_ERR_WIFI_BASE + 13)
#define ESP_ERR_WIFI_WOULD_BLOCK       (ESP_ERR_WIFI_BASE + 14)
#define ESP_ERR_WIFI_NOT_CONNECT       (ESP_ERR_WIFI_BASE + 15)
#define ESP_ERR_WIFI_POST              (ESP_ERR_WIFI_BASE + 18)
#define ESP_ERR_WIFI_INIT_STATE        (ESP_ERR_WIFI_BASE + 19)
#define ESP_ERR_WIFI_STOP_STATE        (ESP_ERR_WIFI_BASE + 20)
#define ESP_ERR_WIFI_NOT_ASSOC         (ESP_ERR_WIFI_BASE + 21)
#define ESP_ERR_WIFI_TX_DISALLOW       (ESP_ERR_WIFI_BASE + 22)
#define ESP_ERR_WIFI_DISCARD           (ESP_ERR_WIFI_BASE + 27)
#define ESP_ERR_WIFI_ROC_IN_PROGRESS   (ESP_ERR_WIFI_BASE + 28)

/* wifi_event_t (WIFI_EVENT base), in declaration order. */
enum net80211_wifi_event {
    NET80211_WIFI_EVENT_WIFI_READY = 0,
    NET80211_WIFI_EVENT_SCAN_DONE = 1,
    NET80211_WIFI_EVENT_STA_START = 2,
    NET80211_WIFI_EVENT_STA_STOP = 3,
    NET80211_WIFI_EVENT_STA_CONNECTED = 4,
    NET80211_WIFI_EVENT_STA_DISCONNECTED = 5,
    NET80211_WIFI_EVENT_STA_AUTHMODE_CHANGE = 6,
    NET80211_WIFI_EVENT_STA_WPS_ER_SUCCESS = 7,
    NET80211_WIFI_EVENT_STA_WPS_ER_FAILED = 8,
    NET80211_WIFI_EVENT_STA_WPS_ER_TIMEOUT = 9,
    NET80211_WIFI_EVENT_STA_WPS_ER_PIN = 10,
    NET80211_WIFI_EVENT_STA_WPS_ER_PBC_OVERLAP = 11,
    NET80211_WIFI_EVENT_AP_START = 12,
    NET80211_WIFI_EVENT_AP_STOP = 13,
    NET80211_WIFI_EVENT_AP_STACONNECTED = 14,
    NET80211_WIFI_EVENT_AP_STADISCONNECTED = 15,
    NET80211_WIFI_EVENT_AP_PROBEREQRECVED = 16,
    NET80211_WIFI_EVENT_FTM_REPORT = 17,
    NET80211_WIFI_EVENT_STA_BSS_RSSI_LOW = 18,
    NET80211_WIFI_EVENT_ACTION_TX_STATUS = 19,
    NET80211_WIFI_EVENT_ROC_DONE = 20,
    NET80211_WIFI_EVENT_STA_BEACON_TIMEOUT = 21,
    NET80211_WIFI_EVENT_CONNECTIONLESS_MODULE_WAKE_INTERVAL_START = 22,
    NET80211_WIFI_EVENT_AP_WPS_RG_SUCCESS = 23,
    NET80211_WIFI_EVENT_AP_WPS_RG_FAILED = 24,
    NET80211_WIFI_EVENT_AP_WPS_RG_TIMEOUT = 25,
    NET80211_WIFI_EVENT_AP_WPS_RG_PIN = 26,
    NET80211_WIFI_EVENT_AP_WPS_RG_PBC_OVERLAP = 27,
    NET80211_WIFI_EVENT_ITWT_SETUP = 28,
    NET80211_WIFI_EVENT_ITWT_TEARDOWN = 29,
    NET80211_WIFI_EVENT_ITWT_PROBE = 30,
    NET80211_WIFI_EVENT_ITWT_SUSPEND = 31,
    NET80211_WIFI_EVENT_TWT_WAKEUP = 32,
    NET80211_WIFI_EVENT_BTWT_SETUP = 33,
    NET80211_WIFI_EVENT_BTWT_TEARDOWN = 34,
    NET80211_WIFI_EVENT_NAN_SYNC_STARTED = 35,
    NET80211_WIFI_EVENT_NAN_SYNC_STOPPED = 36,
    NET80211_WIFI_EVENT_NAN_SVC_MATCH = 37,
    NET80211_WIFI_EVENT_NAN_REPLIED = 38,
    NET80211_WIFI_EVENT_NAN_RECEIVE = 39,
    NET80211_WIFI_EVENT_NDP_INDICATION = 40,
    NET80211_WIFI_EVENT_NDP_CONFIRM = 41,
    NET80211_WIFI_EVENT_NDP_TERMINATED = 42,
    NET80211_WIFI_EVENT_HOME_CHANNEL_CHANGE = 43,
    NET80211_WIFI_EVENT_STA_NEIGHBOR_REP = 44,
    NET80211_WIFI_EVENT_AP_WRONG_PASSWORD = 45,
    NET80211_WIFI_EVENT_STA_BEACON_OFFSET_UNSTABLE = 46,
    NET80211_WIFI_EVENT_DPP_URI_READY = 47,
    NET80211_WIFI_EVENT_DPP_CFG_RECVD = 48,
    NET80211_WIFI_EVENT_DPP_FAILED = 49,
    NET80211_WIFI_EVENT_NAN_PAIRING_INDICATION = 50,
    NET80211_WIFI_EVENT_NAN_PAIRING_CONFIRM = 51,
    NET80211_WIFI_EVENT_NAN_CLUSTER_JOIN = 52,
    NET80211_WIFI_EVENT_MAX = 53,
};

/* Public WIFI_EVENT_STA_CONNECTED payload (wifi_event_sta_connected_t). */
struct wifi_event_sta_connected {
    uint8_t ssid[32];
    uint8_t ssid_len;
    uint8_t bssid[6];
    uint8_t channel;
    uint32_t authmode;               /* wifi_auth_mode_t */
    uint16_t aid;
    uint8_t reserved_2e[2];
};

/* Public WIFI_EVENT_STA_DISCONNECTED payload. */
struct wifi_event_sta_disconnected {
    uint8_t ssid[32];
    uint8_t ssid_len;
    uint8_t bssid[6];
    uint8_t reason;                  /* wifi_err_reason_t */
    int8_t rssi;
};

/* Public WIFI_EVENT_AP_STACONNECTED payload. */
struct wifi_event_ap_staconnected {
    uint8_t mac[6];
    uint8_t aid;
    uint8_t is_mesh_child;
};

/* Public WIFI_EVENT_AP_STADISCONNECTED payload. */
struct wifi_event_ap_stadisconnected {
    uint8_t mac[6];
    uint8_t aid;
    uint8_t is_mesh_child;
    uint16_t reason;
};

/* Public WIFI_EVENT_AP_PROBEREQRECVED payload. */
struct wifi_event_ap_probe_req_rx {
    int32_t rssi;
    uint8_t mac[6];
    uint8_t reserved_0a[2];
};

_Static_assert(offsetof(struct wifi_event_sta_connected, authmode) == 40,
               "STA connected authmode");
_Static_assert(offsetof(struct wifi_event_sta_connected, aid) == 44,
               "STA connected AID");
_Static_assert(sizeof(struct wifi_event_sta_connected) == 48,
               "wifi_event_sta_connected_t size");
_Static_assert(offsetof(struct wifi_event_sta_disconnected, reason) == 39,
               "STA disconnected reason");
_Static_assert(sizeof(struct wifi_event_sta_disconnected) == 41,
               "wifi_event_sta_disconnected_t size");
_Static_assert(sizeof(struct wifi_event_ap_staconnected) == 8,
               "wifi_event_ap_staconnected_t size");
_Static_assert(offsetof(struct wifi_event_ap_staconnected, is_mesh_child) == 7,
               "wifi_event_ap_staconnected_t is_mesh_child");
_Static_assert(sizeof(struct wifi_event_ap_stadisconnected) == 10,
               "wifi_event_ap_stadisconnected_t size");
_Static_assert(offsetof(struct wifi_event_ap_stadisconnected, reason) == 8,
               "wifi_event_ap_stadisconnected_t reason");
_Static_assert(offsetof(struct wifi_event_ap_probe_req_rx, mac) == 4,
               "wifi_event_ap_probe_req_rx_t MAC");
_Static_assert(sizeof(struct wifi_event_ap_probe_req_rx) == 12,
               "wifi_event_ap_probe_req_rx_t size");

/*
 * Public argument values the wrappers check, ESP-IDF v6.1.1
 * esp_wifi_types_generic.h. The retail archive was built with WIFI_IF_NAN
 * (its wrappers reject interface > 2).
 */
#define WIFI_IF_STA                 0
#define WIFI_IF_AP                  1
#define WIFI_IF_NAN                 2
#define WIFI_IF_MAX                 3

/* wifi_mode_t; g_wifi_nvs->opmode holds one of these. */
#define WIFI_MODE_NULL              0
#define WIFI_MODE_STA               1
#define WIFI_MODE_AP                2
#define WIFI_MODE_APSTA             3
#define WIFI_MODE_NAN               4

/* wifi_band_t */
#define WIFI_BAND_2G                1
#define WIFI_BAND_5G                2

/* wifi_second_chan_t */
#define WIFI_SECOND_CHAN_NONE       0
#define WIFI_SECOND_CHAN_ABOVE      1
#define WIFI_SECOND_CHAN_BELOW      2

/* wifi_phy_mode_t */
#define WIFI_PHY_MODE_LR            0
#define WIFI_PHY_MODE_11B           1
#define WIFI_PHY_MODE_11G           2
#define WIFI_PHY_MODE_11A           3
#define WIFI_PHY_MODE_HT20          4
#define WIFI_PHY_MODE_HT40          5

/* wifi_phy_rate_t */
#define WIFI_PHY_RATE_6M            0x0B
#define WIFI_PHY_RATE_MCS0_LGI      0x10

/* wifi_bandwidth_t */
#define WIFI_BW20                   1
#define WIFI_BW40                   2

#define WIFI_BAND_MODE_2G_ONLY      1
#define WIFI_BAND_MODE_5G_ONLY      2
#define WIFI_BAND_MODE_AUTO         3

#define WIFI_PROTOCOL_11B           0x1
#define WIFI_PROTOCOL_11G           0x2
#define WIFI_PROTOCOL_11N           0x4
#define WIFI_PROTOCOL_LR            0x8
#define WIFI_PROTOCOL_11A           0x10
#define WIFI_PROTOCOL_11AC          0x20
#define WIFI_PROTOCOL_11AX          0x40

/* wifi_auth_mode_t (esp_wifi_types_generic.h): wifi_ap_record_t.authmode. */
#define WIFI_AUTH_OPEN              0
#define WIFI_AUTH_WEP               1
#define WIFI_AUTH_WPA_PSK           2
#define WIFI_AUTH_WPA2_PSK          3
#define WIFI_AUTH_WPA_WPA2_PSK      4
#define WIFI_AUTH_ENTERPRISE        5
#define WIFI_AUTH_WPA2_ENTERPRISE   WIFI_AUTH_ENTERPRISE
#define WIFI_AUTH_WPA3_PSK          6
#define WIFI_AUTH_WPA2_WPA3_PSK     7
#define WIFI_AUTH_WAPI_PSK          8
#define WIFI_AUTH_OWE               9
#define WIFI_AUTH_WPA3_ENT_192      10
#define WIFI_AUTH_DPP               13
#define WIFI_AUTH_WPA3_ENTERPRISE   14
#define WIFI_AUTH_WPA2_WPA3_ENTERPRISE 15
#define WIFI_AUTH_WPA_ENTERPRISE    16
#define WIFI_AUTH_UNKNOWN           17
#define WIFI_AUTH_MAX               18

/* wifi_err_reason_t values used by the ordinary station connection path. */
#define WIFI_REASON_STA_LEAVING                        36
#define WIFI_REASON_NO_AP_FOUND                       201
#define WIFI_REASON_CONNECTION_FAIL                   205
#define WIFI_REASON_ASSOC_COMEBACK_TIME_TOO_LONG       208
#define WIFI_REASON_NO_AP_FOUND_W_COMPATIBLE_SECURITY 210
#define WIFI_REASON_NO_AP_FOUND_IN_AUTHMODE_THRESHOLD 211
#define WIFI_REASON_NO_AP_FOUND_IN_RSSI_THRESHOLD     212

#endif
