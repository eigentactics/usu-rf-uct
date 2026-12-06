/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Public Wi-Fi configuration records as the retail ieee80211_ioctl.o
 * handlers see them, and the saved-credential records they copy them into
 * inside *g_wifi_nvs (net80211/nvs.h).
 *
 * struct wifi_sta_config, struct wifi_ap_config and union wifi_config are
 * wifi_sta_config_t, wifi_ap_config_t and wifi_config_t from ESP-IDF v6.1.1
 * components/esp_wifi/include/esp_wifi_types_generic.h, with each enum
 * spelled as uint32_t and each bool as uint8_t. esp_wifi_set_config() copies
 * 184 bytes (sizeof(wifi_config_t)) into the request at +20, where
 * wifi_set_config_process() hands it to wifi_station_set_config_local_2()
 * or wifi_softap_set_config(). Every offset below matches a load in those
 * retail handlers; the bitfields are declared exactly as in ESP-IDF, so
 * their positions follow from the same GCC layout rules.
 */
#ifndef NET80211_CONFIG_H
#define NET80211_CONFIG_H

#include <stddef.h>
#include <stdint.h>

#include "ioctl.h"
#include "wifi_defs.h"

/* wifi_auth_mode_t values come from wifi_defs.h (net80211_authmode in ic.h
 * is internal). The two retired IDF names below are not defined there. */
#define WIFI_AUTH_DUMMY_1           11  /* formerly WIFI_AUTH_WPA3_EXT_PSK */
#define WIFI_AUTH_DUMMY_2           12  /* formerly WIFI_AUTH_WPA3_EXT_PSK_MIXED_MODE */

/*
 * wifi_nvs_set() item IDs. Each ID, key and g_wifi_nvs offset comes from
 * the registration table in wifi_nvs_cfg_init() (wifi_nvs_cfg_item_init
 * calls); the opmode item is registered separately with ID 0.
 */
enum wifi_nvs_item {
    WIFI_NVS_ITEM_OPMODE = 0,             /* "opmode" */
    WIFI_NVS_ITEM_STA_SSID = 1,           /* "sta.ssid" */
    WIFI_NVS_ITEM_STA_AUTHMODE = 2,       /* "sta.authmode" */
    WIFI_NVS_ITEM_STA_PSWD = 3,           /* "sta.pswd" */
    WIFI_NVS_ITEM_STA_PMK = 4,            /* "sta.pmk" */
    WIFI_NVS_ITEM_STA_CHAN = 5,           /* "sta.chan" */
    WIFI_NVS_ITEM_AUTO_CONN = 6,          /* "auto.conn" */
    WIFI_NVS_ITEM_BSSID_SET = 7,          /* "bssid.set" */
    WIFI_NVS_ITEM_STA_BSSID = 8,          /* "sta.bssid" */
    WIFI_NVS_ITEM_STA_LIS_INTVAL = 9,     /* "sta.lis_intval" */
    WIFI_NVS_ITEM_STA_PHYM = 10,          /* "sta.phym" */
    WIFI_NVS_ITEM_STA_PHYBW = 11,         /* "sta.phybw" */
    WIFI_NVS_ITEM_STA_APSW = 12,          /* "sta.apsw" */
    WIFI_NVS_ITEM_STA_APINFO = 13,        /* "sta.apinfo" */
    WIFI_NVS_ITEM_STA_SCAN_METHOD = 14,   /* "sta.scan_method" */
    WIFI_NVS_ITEM_STA_SORT_METHOD = 15,   /* "sta.sort_method" */
    WIFI_NVS_ITEM_STA_MINRSSI = 16,       /* "sta.minrssi" */
    WIFI_NVS_ITEM_STA_MINAUTH = 17,       /* "sta.minauth" */
    WIFI_NVS_ITEM_STA_PMF_E = 18,         /* "sta.pmf_e" */
    WIFI_NVS_ITEM_STA_PMF_R = 19,         /* "sta.pmf_r" */
    WIFI_NVS_ITEM_STA_BTM_E = 20,         /* "sta.btm_e" */
    WIFI_NVS_ITEM_STA_RRM_E = 21,         /* "sta.rrm_e" */
    WIFI_NVS_ITEM_STA_MBO_E = 22,         /* "sta.mbo_e" */
    WIFI_NVS_ITEM_AP_SSID = 23,           /* "ap.ssid" */
    WIFI_NVS_ITEM_AP_PASSWD = 24,         /* "ap.passwd" */
    WIFI_NVS_ITEM_AP_PMK = 25,            /* "ap.pmk" */
    WIFI_NVS_ITEM_AP_CHAN = 26,           /* "ap.chan" */
    WIFI_NVS_ITEM_AP_AUTHMODE = 27,       /* "ap.authmode" */
    WIFI_NVS_ITEM_AP_HIDDEN = 28,         /* "ap.hidden" */
    WIFI_NVS_ITEM_AP_MAX_CONN = 29,       /* "ap.max.conn" */
    WIFI_NVS_ITEM_BCN_INTERVAL = 30,      /* "bcn.interval" */
    WIFI_NVS_ITEM_AP_PHYM = 31,           /* "ap.phym" */
    WIFI_NVS_ITEM_AP_PHYBW = 32,          /* "ap.phybw" */
    WIFI_NVS_ITEM_AP_SNDCHAN = 33,        /* "ap.sndchan" */
    WIFI_NVS_ITEM_AP_PMF_E = 34,          /* "ap.pmf_e" */
    WIFI_NVS_ITEM_AP_PMF_R = 35,          /* "ap.pmf_r" */
    WIFI_NVS_ITEM_AP_P_CIPHER = 36,       /* "ap.p_cipher" */
    WIFI_NVS_ITEM_LORATE = 37,            /* "lorate" */
    WIFI_NVS_ITEM_COUNTRY = 38,           /* "country" */
    WIFI_NVS_ITEM_AP_FTM_R = 39,          /* "ap.ftm_r" */
    WIFI_NVS_ITEM_STA_FT = 40,            /* "sta.ft" */
    WIFI_NVS_ITEM_STA_OWE = 41,           /* "sta.owe" */
    WIFI_NVS_ITEM_STA_TRANS_D = 42,       /* "sta.trans_d" */
    WIFI_NVS_ITEM_STA_SAE_H2E = 43,       /* "sta.sae_h2e" */
    WIFI_NVS_ITEM_STA_SAE_PK_MODE = 44,   /* "sta.sae_pk_mode" */
    WIFI_NVS_ITEM_STA_BSS_RETRY = 45,     /* "sta.bss_retry" */
    WIFI_NVS_ITEM_STA_OWE_DATA = 46,      /* "sta.owe_data" */
    WIFI_NVS_ITEM_STA_HE_DCM = 47,        /* "sta.he_dcm" */
    WIFI_NVS_ITEM_STA_HE_DCM_C_TX = 48,   /* "sta.he_dcm_c_tx" */
    WIFI_NVS_ITEM_STA_HE_DCM_C_RX = 49,   /* "sta.he_dcm_c_rx" */
    WIFI_NVS_ITEM_STA_HE_MCS9_D = 50,     /* "sta.he_mcs9_d" */
    WIFI_NVS_ITEM_STA_HE_SU_B_D = 51,     /* "sta.he_su_b_d" */
    WIFI_NVS_ITEM_STA_HE_SU_B_F_D = 52,   /* "sta.he_su_b_f_d" */
    WIFI_NVS_ITEM_STA_HE_MU_B_F_D = 53,   /* "sta.he_mu_b_f_d" */
    WIFI_NVS_ITEM_STA_HE_CQI_F_D = 54,    /* "sta.he_cqi_f_d" */
    WIFI_NVS_ITEM_STA_SAE_H2E_ID = 55,    /* "sta.sae_h2e_id" */
    WIFI_NVS_ITEM_AP_SAE_H2E = 56,        /* "ap.sae_h2e" */
    WIFI_NVS_ITEM_AP_PMK_INFO = 57,       /* "ap.pmk_info" */
    WIFI_NVS_ITEM_NAN_PHYM = 58,          /* "nan.phym" */
    WIFI_NVS_ITEM_NAN_OWN_NIK = 59,       /* "nan.own_nik" */
    WIFI_NVS_ITEM_NAN_PEER_CREDS = 60,    /* "nan.peer_creds" */
    WIFI_NVS_ITEM_STA_PWR_RESET = 61,     /* "sta.pwr_reset" */
    WIFI_NVS_ITEM_BAND_MODE = 62,         /* "band_mode" */
    WIFI_NVS_ITEM_STA_PHYM5G = 63,        /* "sta.phym5g" */
    WIFI_NVS_ITEM_AP_PHYM5G = 64,         /* "ap.phym5g" */
    WIFI_NVS_ITEM_STA_PHYBW5G = 65,       /* "sta.phybw5g" */
    WIFI_NVS_ITEM_AP_PHYBW5G = 66,        /* "ap.phybw5g" */
    WIFI_NVS_ITEM_AP_SNDCHAN5G = 67,      /* "ap.sndchan5g" */
    WIFI_NVS_ITEM_AP_CHAN5G = 68,         /* "ap.chan5g" */
    WIFI_NVS_ITEM_AP_CHANISSET = 69,      /* "ap.chanisset" */
    WIFI_NVS_ITEM_AP_CHAN5GISSET = 70,    /* "ap.chan5gisset" */
    WIFI_NVS_ITEM_STA_LOWRATE = 71,       /* "sta.lowrate" */
    WIFI_NVS_ITEM_AP_LOWRATE = 72,        /* "ap.lowrate" */
    WIFI_NVS_ITEM_STA_RSSI_5G_ADJ = 73,   /* "sta.rssi_5g_adj" */
    WIFI_NVS_ITEM_AP_CSA_COUNT = 74,      /* "ap.csa_count" */
    WIFI_NVS_ITEM_AP_DTIM_PERIOD = 75,    /* "ap.dtim_period" */
    WIFI_NVS_ITEM_AP_TRANS_D = 76,        /* "ap.trans_d" */
    WIFI_NVS_ITEM_AP_SAE_EXT = 77,        /* "ap.sae_ext" */
    WIFI_NVS_ITEM_AP_BSSMAXIDLE = 78,     /* "ap.bssmaxidle" */
    WIFI_NVS_ITEM_AP_PRO_KEEP_A = 79,     /* "ap.pro_keep_a" */
    WIFI_NVS_ITEM_AP_GTK_REKEY = 80,      /* "ap.gtk_rekey" */
    WIFI_NVS_ITEM_STA_VHT_SU_B_D = 81,    /* "sta.vht_su_b_d" */
    WIFI_NVS_ITEM_STA_VHT_MU_B_D = 82,    /* "sta.vht_mu_b_d" */
    WIFI_NVS_ITEM_STA_VHT_MCS8_E = 83,    /* "sta.vht_mcs8_e" */
    WIFI_NVS_ITEM_AP_OWE_ENABLED = 84,    /* "ap.owe_enabled" */
    WIFI_NVS_ITEM_STA_INA_TIME = 85,      /* "sta.ina_time" */
    WIFI_NVS_ITEM_AP_INA_TIME = 86,       /* "ap.ina_time" */
    WIFI_NVS_ITEM_STA_WPA3_COM_D = 87,    /* "sta.wpa3_com_d" */
    WIFI_NVS_ITEM_AP_WPA3_COM = 88,       /* "ap.wpa3_com" */
    WIFI_NVS_ITEM_STA_MAXBW2G = 89,       /* "sta.maxbw2g" */
    WIFI_NVS_ITEM_STA_MAXBW5G = 90,       /* "sta.maxbw5g" */
};

/* wifi_cipher_type_t */
#define WIFI_CIPHER_TYPE_NONE       0
#define WIFI_CIPHER_TYPE_WEP40      1
#define WIFI_CIPHER_TYPE_WEP104     2
#define WIFI_CIPHER_TYPE_TKIP       3
#define WIFI_CIPHER_TYPE_CCMP       4
#define WIFI_CIPHER_TYPE_TKIP_CCMP  5
#define WIFI_CIPHER_TYPE_AES_CMAC128 6
#define WIFI_CIPHER_TYPE_SMS4       7
#define WIFI_CIPHER_TYPE_GCMP       8
#define WIFI_CIPHER_TYPE_GCMP256    9
#define WIFI_CIPHER_TYPE_AES_GMAC128 10
#define WIFI_CIPHER_TYPE_AES_GMAC256 11

#define SAE_H2E_IDENTIFIER_LEN      32

/* wifi_scan_threshold_t */
struct wifi_scan_threshold {
    int8_t rssi;                     /* +0 */
    uint8_t reserved_1[3];
    uint32_t authmode;               /* +4: wifi_auth_mode_t */
    uint8_t rssi_5g_adjustment;      /* +8 */
    uint8_t reserved_9[3];
};

/* wifi_pmf_config_t */
struct wifi_pmf_config {
    uint8_t capable;                 /* +0: bool, deprecated */
    uint8_t required;                /* +1: bool */
};

/* wifi_sta_config_t */
struct wifi_sta_config {
    uint8_t ssid[32];                /* +0 */
    uint8_t password[64];            /* +32 */
    uint32_t scan_method;            /* +96: wifi_scan_method_t */
    uint8_t bssid_set;               /* +100: bool */
    uint8_t bssid[6];                /* +101 */
    uint8_t channel;                 /* +107 */
    uint16_t listen_interval;        /* +108 */
    uint8_t reserved_10a[2];
    uint32_t sort_method;            /* +112: wifi_sort_method_t */
    struct wifi_scan_threshold threshold; /* +116 */
    struct wifi_pmf_config pmf_cfg;  /* +128 */
    uint32_t rm_enabled : 1;         /* +130 bit 0 (bit 16 of the word at +128) */
    uint32_t btm_enabled : 1;
    uint32_t mbo_enabled : 1;
    uint32_t ft_enabled : 1;
    uint32_t owe_enabled : 1;
    uint32_t transition_disable : 1;
    uint32_t disable_wpa3_compatible_mode : 1;
    uint32_t reserved1 : 25;         /* +132: does not fit in the +128 word */
    uint32_t sae_pwe_h2e;            /* +136: wifi_sae_pwe_method_t */
    uint32_t sae_pk_mode;            /* +140: wifi_sae_pk_mode_t */
    uint8_t failure_retry_cnt;       /* +144 */
    uint32_t he_dcm_set : 1;         /* +145 bit 0 (bit 8 of the word at +144) */
    uint32_t he_dcm_max_constellation_tx : 2;
    uint32_t he_dcm_max_constellation_rx : 2;
    uint32_t he_mcs9_enabled : 1;
    uint32_t he_su_beamformee_disabled : 1;
    uint32_t he_trig_su_bmforming_feedback_disabled : 1;
    uint32_t he_trig_mu_bmforming_partial_feedback_disabled : 1;
    uint32_t he_trig_cqi_feedback_disabled : 1;
    uint32_t vht_su_beamformee_disabled : 1;
    uint32_t vht_mu_beamformee_disabled : 1;
    uint32_t vht_mcs8_enabled : 1;
    uint32_t max_bandwidth_negotiation_enabled_2g : 1; /* bit 21 of the word at +144 */
    uint32_t max_bandwidth_negotiation_enabled_5g : 1; /* bit 22 of the word at +144 */
    uint32_t reserved2 : 17;         /* +148: does not fit in the +144 word */
    uint8_t sae_h2e_identifier[SAE_H2E_IDENTIFIER_LEN]; /* +151 */
};

/* wifi_bss_max_idle_config_t */
struct wifi_bss_max_idle_config {
    uint16_t period;                 /* +0 */
    uint8_t protected_keep_alive;    /* +2: bool */
};

/* wifi_ap_config_t */
struct wifi_ap_config {
    uint8_t ssid[32];                /* +0 */
    uint8_t password[64];            /* +32 */
    uint8_t ssid_len;                /* +96 */
    uint8_t channel;                 /* +97 */
    uint8_t reserved_62[2];
    uint32_t authmode;               /* +100: wifi_auth_mode_t */
    uint8_t ssid_hidden;             /* +104 */
    uint8_t max_connection;          /* +105 */
    uint16_t beacon_interval;        /* +106 */
    uint8_t csa_count;               /* +108 */
    uint8_t dtim_period;             /* +109 */
    uint8_t reserved_6e[2];
    uint32_t pairwise_cipher;        /* +112: wifi_cipher_type_t */
    uint8_t ftm_responder;           /* +116: bool */
    struct wifi_pmf_config pmf_cfg;  /* +117 */
    uint8_t reserved_77;
    uint32_t sae_pwe_h2e;            /* +120: wifi_sae_pwe_method_t */
    uint8_t transition_disable : 1;  /* +124 bit 0 */
    uint8_t sae_ext : 1;             /* +124 bit 1 */
    uint8_t wpa3_compatible_mode : 1; /* +124 bit 2 */
    uint8_t reserved : 5;
    uint8_t reserved_7d;
    struct wifi_bss_max_idle_config bss_max_idle_cfg; /* +126 */
    uint16_t gtk_rekey_interval;     /* +130 */
};

/*
 * Byte offsets of the bitfield storage units, for code that reads them as
 * whole words: wifi_sta_config_t rm_enabled..disable_wpa3_compatible_mode
 * are bits 16..22 of the word at +128 (bits 0..6 of the byte at +130),
 * max_bandwidth_negotiation_enabled_2g/_5g bits 21/22 of the word at +144,
 * and wifi_ap_config_t transition_disable/sae_ext/wpa3_compatible_mode bits
 * 0..2 of the byte at +124.
 */
#define WIFI_STA_CONFIG_FLAGS_OFFSET    128
#define WIFI_STA_CONFIG_FLAGS2_OFFSET   144
#define WIFI_AP_CONFIG_FLAGS_OFFSET     124

/* wifi_config_t; the retail target has no NAN, so only ap and sta matter. */
union wifi_config {
    struct wifi_ap_config ap;
    struct wifi_sta_config sta;
};

_Static_assert(sizeof(struct wifi_scan_threshold) == 12, "wifi_scan_threshold_t size");
_Static_assert(offsetof(struct wifi_scan_threshold, authmode) == 4, "threshold.authmode");
_Static_assert(offsetof(struct wifi_scan_threshold, rssi_5g_adjustment) == 8, "threshold.rssi_5g_adjustment");
_Static_assert(sizeof(struct wifi_pmf_config) == 2, "wifi_pmf_config_t size");
_Static_assert(offsetof(struct wifi_sta_config, password) == 32, "sta.password");
_Static_assert(offsetof(struct wifi_sta_config, scan_method) == 96, "sta.scan_method");
_Static_assert(offsetof(struct wifi_sta_config, bssid_set) == 100, "sta.bssid_set");
_Static_assert(offsetof(struct wifi_sta_config, bssid) == 101, "sta.bssid");
_Static_assert(offsetof(struct wifi_sta_config, channel) == 107, "sta.channel");
_Static_assert(offsetof(struct wifi_sta_config, listen_interval) == 108, "sta.listen_interval");
_Static_assert(offsetof(struct wifi_sta_config, sort_method) == 112, "sta.sort_method");
_Static_assert(offsetof(struct wifi_sta_config, threshold) == 116, "sta.threshold");
_Static_assert(offsetof(struct wifi_sta_config, pmf_cfg) == 128, "sta.pmf_cfg");
_Static_assert(offsetof(struct wifi_sta_config, sae_pwe_h2e) == 136, "sta.sae_pwe_h2e");
_Static_assert(offsetof(struct wifi_sta_config, sae_pk_mode) == 140, "sta.sae_pk_mode");
_Static_assert(offsetof(struct wifi_sta_config, failure_retry_cnt) == 144, "sta.failure_retry_cnt");
_Static_assert(offsetof(struct wifi_sta_config, sae_h2e_identifier) == 151, "sta.sae_h2e_identifier");
_Static_assert(sizeof(struct wifi_sta_config) == 184, "wifi_sta_config_t size");
_Static_assert(sizeof(struct wifi_bss_max_idle_config) == 4, "wifi_bss_max_idle_config_t size");
_Static_assert(offsetof(struct wifi_ap_config, ssid_len) == 96, "ap.ssid_len");
_Static_assert(offsetof(struct wifi_ap_config, channel) == 97, "ap.channel");
_Static_assert(offsetof(struct wifi_ap_config, authmode) == 100, "ap.authmode");
_Static_assert(offsetof(struct wifi_ap_config, ssid_hidden) == 104, "ap.ssid_hidden");
_Static_assert(offsetof(struct wifi_ap_config, max_connection) == 105, "ap.max_connection");
_Static_assert(offsetof(struct wifi_ap_config, beacon_interval) == 106, "ap.beacon_interval");
_Static_assert(offsetof(struct wifi_ap_config, csa_count) == 108, "ap.csa_count");
_Static_assert(offsetof(struct wifi_ap_config, dtim_period) == 109, "ap.dtim_period");
_Static_assert(offsetof(struct wifi_ap_config, pairwise_cipher) == 112, "ap.pairwise_cipher");
_Static_assert(offsetof(struct wifi_ap_config, ftm_responder) == 116, "ap.ftm_responder");
_Static_assert(offsetof(struct wifi_ap_config, pmf_cfg) == 117, "ap.pmf_cfg");
_Static_assert(offsetof(struct wifi_ap_config, sae_pwe_h2e) == 120, "ap.sae_pwe_h2e");
_Static_assert(offsetof(struct wifi_ap_config, bss_max_idle_cfg) == 126, "ap.bss_max_idle_cfg");
_Static_assert(offsetof(struct wifi_ap_config, gtk_rekey_interval) == 130, "ap.gtk_rekey_interval");
_Static_assert(sizeof(struct wifi_ap_config) == 132, "wifi_ap_config_t size");
_Static_assert(offsetof(struct wifi_sta_config, pmf_cfg) == WIFI_STA_CONFIG_FLAGS_OFFSET, "sta flags word");
_Static_assert(offsetof(struct wifi_sta_config, failure_retry_cnt) == WIFI_STA_CONFIG_FLAGS2_OFFSET, "sta flags2 word");
_Static_assert(offsetof(struct wifi_ap_config, reserved_7d) == WIFI_AP_CONFIG_FLAGS_OFFSET + 1, "ap flags byte");
_Static_assert(sizeof(union wifi_config) == 184, "wifi_config_t size (esp_wifi_set_config copies 184 bytes)");

/*
 * WIFI_IOCTL_SET_CONFIG request: a wifi_ioctl_req whose tail, from arg3 on,
 * holds the copied wifi_config_t. arg.u8 is the wifi_interface_t.
 */
struct wifi_set_config_req {
    union {
        struct wifi_ioctl_req req;
        struct {
            uint8_t head[offsetof(struct wifi_ioctl_req, arg3)];
            union wifi_config config; /* +20 */
        };
    };
};

_Static_assert(offsetof(struct wifi_set_config_req, config) == 20, "set_config request config");

/*
 * Argument blocks passed through esp_wifi_ipc_internal() by the legacy and
 * band-aware configured-channel getters. These are private API records, not
 * wifi_ioctl_req instances: the worker runs directly on the Wi-Fi task.
 */
struct wifi_config_channel_args {
    uint32_t interface;              /* +0: wifi_interface_t */
    uint8_t reserved_4;              /* +4: caller writes zero */
    uint8_t reserved_5[3];
    uint32_t reserved_8;             /* +8: caller writes zero */
    uint8_t *primary;                /* +12 */
    uint8_t *secondary;              /* +16 */
};

struct wifi_band_config_channel_args {
    uint32_t band;                   /* +0: wifi_band_t */
    uint32_t interface;              /* +4: wifi_interface_t */
    uint8_t *primary;                /* +8 */
    uint8_t *secondary;              /* +12 */
};

_Static_assert(offsetof(struct wifi_config_channel_args, primary) == 12,
               "configured channel primary");
_Static_assert(offsetof(struct wifi_config_channel_args, secondary) == 16,
               "configured channel secondary");
_Static_assert(sizeof(struct wifi_config_channel_args) == 20,
               "configured channel args");
_Static_assert(offsetof(struct wifi_band_config_channel_args, interface) == 4,
               "band configured channel interface");
_Static_assert(offsetof(struct wifi_band_config_channel_args, primary) == 8,
               "band configured channel primary");
_Static_assert(offsetof(struct wifi_band_config_channel_args, secondary) == 12,
               "band configured channel secondary");
_Static_assert(sizeof(struct wifi_band_config_channel_args) == 16,
               "band configured channel args");

/* Shared argument block for the public inactivity-time getter/setter workers. */
struct wifi_inactive_time_args {
    uint32_t interface;              /* +0: wifi_interface_t */
    uint16_t *inactive_time;         /* +4 */
};

_Static_assert(offsetof(struct wifi_inactive_time_args, inactive_time) == 4,
               "inactive time output");
_Static_assert(sizeof(struct wifi_inactive_time_args) == 8,
               "inactive time args");

/* Per-peer negotiated channel and bandwidth queries run through Wi-Fi IPC. */
struct wifi_negotiated_bandwidth_args {
    uint32_t interface;              /* +0: wifi_interface_t */
    uint8_t station_index;           /* +4: SoftAP station slot, 1..15 */
    uint8_t *bandwidth;              /* +8: wifi_bandwidth_t result */
    uint32_t reserved_c;             /* +12: caller writes zero */
    uint32_t reserved_10;            /* +16: caller writes zero */
};

struct wifi_negotiated_channel_args {
    uint32_t interface;              /* +0: wifi_interface_t */
    uint8_t station_index;           /* +4: SoftAP station slot, 1..15 */
    uint32_t reserved_8;             /* +8: caller writes zero */
    uint8_t *primary;                /* +12 */
    uint8_t *secondary;              /* +16 */
};

_Static_assert(offsetof(struct wifi_negotiated_bandwidth_args, bandwidth) == 8,
               "negotiated bandwidth output");
_Static_assert(sizeof(struct wifi_negotiated_bandwidth_args) == 20,
               "negotiated bandwidth args");
_Static_assert(offsetof(struct wifi_negotiated_channel_args, primary) == 12,
               "negotiated channel primary");
_Static_assert(offsetof(struct wifi_negotiated_channel_args, secondary) == 16,
               "negotiated channel secondary");
_Static_assert(sizeof(struct wifi_negotiated_channel_args) == 20,
               "negotiated channel args");

/* esp_wifi_ap_get_sta_aid() input/output pointers passed through Wi-Fi IPC. */
struct wifi_ap_get_sta_aid_args {
    const uint8_t *mac;              /* +0 */
    uint16_t *aid;                   /* +4 */
};

_Static_assert(offsetof(struct wifi_ap_get_sta_aid_args, aid) == 4,
               "AP station AID output");
_Static_assert(sizeof(struct wifi_ap_get_sta_aid_args) == 8,
               "AP station AID args");

/*
 * The length-prefixed SSID stored in g_wifi_nvs->sta_ssid and ->ap_ssid
 * (36 bytes each): wifi_station_set_config_local_2() stores
 * strnlen(ssid, 32) at +0 and copies the 32 SSID bytes to +4.
 */
struct wifi_nvs_ssid {
    uint32_t len;                    /* +0 */
    uint8_t ssid[32];                /* +4 */
};

_Static_assert(sizeof(struct wifi_nvs_ssid) == 36, "nvs ssid size");

/*
 * One of the five saved-AP records in g_wifi_nvs->sta_apinfo ("sta.apinfo",
 * 700 bytes), selected by g_wifi_nvs->sta_apsw[1].
 * wifi_station_set_config_local_2() copies the SSID, password and BSSID
 * into it; wifi_set_config_process() validates the PMK with
 * wifi_pmk_is_valid(); wifi_station_save_ap_channel() stores the channel.
 */
struct wifi_nvs_saved_ap {
    struct wifi_nvs_ssid ssid;       /* +0 */
    uint8_t password[64];            /* +36 */
    uint8_t bssid_set;               /* +100 */
    uint8_t bssid[6];                /* +101 */
    uint8_t pmk[32];                 /* +107: 0xff-filled when invalidated */
    uint8_t channel;                 /* +139 */
};

#define WIFI_NVS_SAVED_AP_NUM 5

_Static_assert(offsetof(struct wifi_nvs_saved_ap, password) == 36, "saved_ap.password");
_Static_assert(offsetof(struct wifi_nvs_saved_ap, bssid_set) == 100, "saved_ap.bssid_set");
_Static_assert(offsetof(struct wifi_nvs_saved_ap, bssid) == 101, "saved_ap.bssid");
_Static_assert(offsetof(struct wifi_nvs_saved_ap, pmk) == 107, "saved_ap.pmk");
_Static_assert(offsetof(struct wifi_nvs_saved_ap, channel) == 139, "saved_ap.channel");
_Static_assert(sizeof(struct wifi_nvs_saved_ap) * WIFI_NVS_SAVED_AP_NUM == 700, "sta.apinfo size");

/*
 * g_wifi_nvs->ap_pmk_info ("ap.pmk_info", 132 bytes): the SoftAP SSID and
 * passphrase the cached PMK was derived from. wifi_softap_set_config()
 * copies ap_ssid and ap_passwd here and derives pmk with
 * pbkdf2(password, ssid.ssid, ssid.len, 4096, pmk, 32);
 * esp_wifi_ap_get_prof_pmk_internal() returns pmk.
 */
struct wifi_nvs_ap_pmk_info {
    struct wifi_nvs_ssid ssid;       /* +0 */
    uint8_t password[64];            /* +36 */
    uint8_t pmk[32];                 /* +100 */
};

_Static_assert(offsetof(struct wifi_nvs_ap_pmk_info, password) == 36, "ap_pmk_info.password");
_Static_assert(offsetof(struct wifi_nvs_ap_pmk_info, pmk) == 100, "ap_pmk_info.pmk");
_Static_assert(sizeof(struct wifi_nvs_ap_pmk_info) == 132, "ap.pmk_info size");

#endif /* NET80211_CONFIG_H */
