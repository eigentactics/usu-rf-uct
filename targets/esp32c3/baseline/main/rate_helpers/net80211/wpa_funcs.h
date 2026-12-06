/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Supplicant callback table that wpa_supplicant registers with
 * esp_wifi_register_wpa_cb_internal() and net80211 keeps in g_ic.wpa_cb.
 *
 * Copied from struct wpa_funcs in ESP-IDF v6.1.1
 * components/wpa_supplicant/esp_supplicant/src/esp_wifi_driver.h, in the
 * same order. Supplicant-only parameter types (wpa_station_join_param_t,
 * wifi_wpa_ie_t) are left incomplete; the standalone verifiers compile
 * without the IDF include path.
 */
#ifndef NET80211_WPA_FUNCS_H
#define NET80211_WPA_FUNCS_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct wifi_wpa_ie;

/* Parameters passed from cnx_node_join() into the SoftAP authenticator. */
struct wpa_station_join_param {
    void **sm;
    uint8_t *bssid;
    uint8_t *wpa_ie;
    uint8_t *rsnxe;
    bool *pmf_enable;
    uint8_t *pairwise_cipher;
    uint8_t *rsn_selection_ie;
    uint8_t *owe_dhie;
    int subtype;
    uint16_t rsnxe_len;
    uint8_t wpa_ie_len;
    uint8_t owe_dh_len;
};

struct wpa_funcs {
    bool (*wpa_sta_init)(void);
    bool (*wpa_sta_deinit)(void);
    int (*wpa_sta_connect)(uint8_t *bssid);
    void (*wpa_sta_connected_cb)(uint8_t *bssid);
    void (*wpa_sta_disconnected_cb)(uint8_t reason_code);
    int (*wpa_sta_rx_eapol)(uint8_t *src_addr, uint8_t *buf, uint32_t len);
    bool (*wpa_sta_in_4way_handshake)(void);
    void *(*wpa_ap_init)(void);
    bool (*wpa_ap_deinit)(void *data);
    bool (*wpa_ap_join)(struct wpa_station_join_param *join);
    bool (*wpa_ap_remove)(uint8_t *bssid);
    uint8_t *(*wpa_ap_get_wpa_ie)(size_t *len);
    bool (*wpa_ap_rx_eapol)(void *hapd_data, void *sm, uint8_t *data, size_t data_len);
    void (*wpa_ap_get_peer_spp_msg)(void *sm, bool *spp_cap, bool *spp_req);
    char *(*wpa_config_parse_string)(const char *value, size_t *len);
    int (*wpa_parse_wpa_ie)(const uint8_t *wpa_ie, size_t wpa_ie_len, struct wifi_wpa_ie *data);
    int (*wpa_config_bss)(uint8_t *bssid);
    int (*wpa_michael_mic_failure)(uint16_t is_unicast);
    uint8_t *(*wpa3_build_sae_msg)(uint8_t *bssid, uint32_t type, size_t *len);
    int (*wpa3_parse_sae_msg)(uint8_t *buf, size_t len, uint32_t type, uint16_t status);
    int (*wpa3_hostap_handle_auth)(uint8_t *buf, size_t len, uint32_t type, uint16_t status, uint8_t *bssid);
    int (*wpa_sta_rx_mgmt)(uint8_t type, uint8_t *frame, size_t len, uint8_t *sender, int8_t rssi, uint8_t channel, uint64_t current_tsf);
    void (*wpa_config_done)(void);
    uint8_t *(*owe_build_dhie)(uint16_t group);
    int (*owe_process_assoc_resp)(const uint8_t *rsn_ie, size_t rsn_len, const uint8_t *dh_ie, size_t dh_len);
    void (*wpa_sta_clear_curr_pmksa)(void);
    void (*wpa_config_reload)(void);
    int (*wpa_parse_wpa_ie_scan_only)(const uint8_t *wpa_ie, size_t wpa_ie_len, struct wifi_wpa_ie *data);
};

/*
 * Enterprise (EAP) callback table registered with
 * esp_wifi_register_wpa2_cb_internal() and kept in g_ic.wpa2_cb. Copied from
 * struct wpa2_funcs in the same ESP-IDF header.
 */
struct wpa2_funcs {
    int (*wpa2_sm_rx_eapol)(uint8_t *src_addr, uint8_t *buf, uint32_t len, uint8_t *bssid);
    int (*wpa2_start)(void);
    uint8_t (*wpa2_get_state)(void);
    int (*wpa2_init)(void);
    void (*wpa2_deinit)(void);
};

/* wpa2_ent_eap_state_t (esp_wifi_driver.h), stored in g_ic.wpa2_ent_state. */
enum wpa2_ent_eap_state {
    WPA2_ENT_EAP_STATE_NOT_START = 0,
    WPA2_ENT_EAP_STATE_IN_PROGRESS = 1,
    WPA2_ENT_EAP_STATE_SUCCESS = 2,
    WPA2_ENT_EAP_STATE_FAIL = 3,
};

_Static_assert(offsetof(struct wpa_funcs, wpa_ap_remove) == 40, "wpa_ap_remove");
_Static_assert(offsetof(struct wpa_funcs, wpa_parse_wpa_ie_scan_only) == 108, "last entry");
_Static_assert(sizeof(struct wpa_funcs) == 112, "28 entries");
_Static_assert(offsetof(struct wpa2_funcs, wpa2_deinit) == 16, "wpa2_deinit");
_Static_assert(offsetof(struct wpa_station_join_param, rsnxe) == 12,
               "join rsnxe");
_Static_assert(offsetof(struct wpa_station_join_param, subtype) == 32,
               "join subtype");
_Static_assert(offsetof(struct wpa_station_join_param, rsnxe_len) == 36,
               "join rsnxe_len");
_Static_assert(sizeof(struct wpa_station_join_param) == 40,
               "join parameter size");

#endif
