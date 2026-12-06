/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Layout of *g_wifi_nvs (backing storage s_wifi_nvs, 1484 bytes), the
 * persistent Wi-Fi configuration cache owned by ieee80211_nvs.o.
 *
 * Every field name and offset comes directly from the NVS item registration
 * table in wifi_nvs_cfg_init() (plus nvs_handle at +0x410 from wifi_nvs_init /
 * wifi_nvs_commit / wifi_nvs_deinit) and is cross-checked against retail RV32
 * loads/stores (tools/structmap.py). Offsets are pinned by _Static_assert.
 */
#ifndef NET80211_NVS_H
#define NET80211_NVS_H

#include <stddef.h>
#include <stdint.h>

#include "regdomain.h"

/*
 * Cached open/OWE transition pair stored in the "sta.owe_data" NVS item.
 * The scan parser fills each half from the matching transition beacon;
 * connection completion persists the record only when both channels exist.
 */
struct wifi_owe_transition_data {
    uint32_t owe_ssid_len;           /* +0x00 */
    uint8_t owe_ssid[32];            /* +0x04 */
    uint32_t open_ssid_len;          /* +0x24 */
    uint8_t open_ssid[32];           /* +0x28 */
    uint8_t open_bssid[6];           /* +0x48 */
    uint8_t owe_bssid[6];            /* +0x4e */
    uint8_t open_channel;            /* +0x54 */
    uint8_t owe_channel;             /* +0x55 */
    uint8_t reserved_56[2];
};

struct wifi_nvs {
    uint8_t opmode;                  /* +0x000 (   0): "opmode" */
    uint8_t lorate;                  /* +0x001 (   1): "lorate" */
    uint8_t reserved_002[2];
    uint8_t sta_ssid[36];            /* +0x004 (   4): "sta.ssid" (len + 32B ssid) */
    uint8_t reserved_028[6];
    uint8_t sta_authmode;            /* +0x02e (  46): "sta.authmode" */
    uint8_t sta_pswd[65];            /* +0x02f (  47): "sta.pswd" */
    uint8_t sta_pmk[32];             /* +0x070 ( 112): "sta.pmk" */
    uint8_t sta_chan;                /* +0x090 ( 144): "sta.chan" */
    uint8_t auto_conn;               /* +0x091 ( 145): "auto.conn" */
    uint8_t bssid_set;               /* +0x092 ( 146): "bssid.set" */
    uint8_t sta_bssid[6];            /* +0x093 ( 147): "sta.bssid" */
    uint8_t reserved_099;
    uint16_t sta_lis_intval;         /* +0x09a ( 154): "sta.lis_intval" */
    uint8_t sta_phym;                /* +0x09c ( 156): "sta.phym" */
    uint8_t sta_phybw;               /* +0x09d ( 157): "sta.phybw" */
    uint8_t sta_apsw[2];             /* +0x09e ( 158): "sta.apsw" */
    uint8_t sta_apinfo[700];         /* +0x0a0 ( 160): "sta.apinfo" */
    uint8_t sta_scan_method;         /* +0x35c ( 860): "sta.scan_method" */
    uint8_t sta_sort_method;         /* +0x35d ( 861): "sta.sort_method" */
    int8_t sta_minrssi;              /* +0x35e ( 862): "sta.minrssi" */
    uint8_t sta_minauth;             /* +0x35f ( 863): "sta.minauth" */
    uint8_t sta_pmf_e;               /* +0x360 ( 864): "sta.pmf_e" */
    uint8_t sta_pmf_r;               /* +0x361 ( 865): "sta.pmf_r" */
    uint8_t sta_rrm_e;               /* +0x362 ( 866): "sta.rrm_e" */
    uint8_t sta_btm_e;               /* +0x363 ( 867): "sta.btm_e" */
    uint8_t sta_mbo_e;               /* +0x364 ( 868): "sta.mbo_e" */
    uint8_t reserved_365[3];
    uint8_t ap_ssid[36];             /* +0x368 ( 872): "ap.ssid" */
    uint8_t reserved_38c[6];
    uint8_t ap_passwd[65];           /* +0x392 ( 914): "ap.passwd" */
    uint8_t ap_pmk[32];              /* +0x3d3 ( 979): "ap.pmk" */
    uint8_t ap_chan;                 /* +0x3f3 (1011): "ap.chan" */
    uint8_t ap_authmode;             /* +0x3f4 (1012): "ap.authmode" */
    uint8_t ap_hidden;               /* +0x3f5 (1013): "ap.hidden" */
    uint8_t ap_max_conn;             /* +0x3f6 (1014): "ap.max.conn" */
    uint8_t reserved_3f7;
    uint16_t bcn_interval;           /* +0x3f8 (1016): "bcn.interval" */
    uint8_t ap_phym;                 /* +0x3fa (1018): "ap.phym" */
    uint8_t ap_phybw;                /* +0x3fb (1019): "ap.phybw" */
    uint8_t ap_sndchan;              /* +0x3fc (1020): "ap.sndchan" */
    uint8_t ap_pmf_e;                /* +0x3fd (1021): "ap.pmf_e" */
    uint8_t ap_pmf_r;                /* +0x3fe (1022): "ap.pmf_r" */
    uint8_t ap_p_cipher;             /* +0x3ff (1023): "ap.p_cipher" */
    uint8_t ap_ftm_r;                /* +0x400 (1024): "ap.ftm_r" */
    uint8_t ap_sae_ext;              /* +0x401 (1025): "ap.sae_ext" */
    uint16_t ap_gtk_rekey;           /* +0x402 (1026): "ap.gtk_rekey" */
    struct wifi_country country;     /* +0x404 (1028): "country" (wifi_country_t) */
    uint32_t nvs_handle;             /* +0x410 (1040): NVS handle opened by wifi_nvs_init() */
    uint8_t sta_ft;                  /* +0x414 (1044): "sta.ft" */
    uint8_t sta_owe;                 /* +0x415 (1045): "sta.owe" */
    uint8_t sta_trans_d;             /* +0x416 (1046): "sta.trans_d" */
    uint8_t sta_sae_h2e;             /* +0x417 (1047): "sta.sae_h2e" */
    uint8_t sta_sae_pk_mode;         /* +0x418 (1048): "sta.sae_pk_mode" */
    uint8_t reserved_419[3];
    union {
        uint8_t sta_owe_data[88];    /* +0x41c (1052): "sta.owe_data" */
        struct wifi_owe_transition_data sta_owe_transition;
    };
    uint8_t sta_bss_retry;           /* +0x474 (1140): "sta.bss_retry" */
    uint8_t sta_he_dcm;              /* +0x475 (1141): "sta.he_dcm" */
    uint8_t sta_he_dcm_c_tx;         /* +0x476 (1142): "sta.he_dcm_c_tx" */
    uint8_t sta_he_dcm_c_rx;         /* +0x477 (1143): "sta.he_dcm_c_rx" */
    uint8_t sta_he_mcs9_d;           /* +0x478 (1144): "sta.he_mcs9_d" */
    uint8_t sta_he_su_b_d;           /* +0x479 (1145): "sta.he_su_b_d" */
    uint8_t sta_he_su_b_f_d;         /* +0x47a (1146): "sta.he_su_b_f_d" */
    uint8_t sta_he_mu_b_f_d;         /* +0x47b (1147): "sta.he_mu_b_f_d" */
    uint8_t sta_he_cqi_f_d;          /* +0x47c (1148): "sta.he_cqi_f_d" */
    uint8_t sta_sae_h2e_id[32];      /* +0x47d (1149): "sta.sae_h2e_id" */
    uint8_t sta_pwr_reset;           /* +0x49d (1181): "sta.pwr_reset" */
    uint8_t sta_phym5g;              /* +0x49e (1182): "sta.phym5g" */
    uint8_t sta_phybw5g;             /* +0x49f (1183): "sta.phybw5g" */
    uint8_t sta_rssi_5g_adj;         /* +0x4a0 (1184): "sta.rssi_5g_adj" */
    uint8_t sta_lowrate;             /* +0x4a1 (1185): "sta.lowrate" */
    uint8_t sta_vht_su_b_d;          /* +0x4a2 (1186): "sta.vht_su_b_d" */
    uint8_t sta_vht_mu_b_d;          /* +0x4a3 (1187): "sta.vht_mu_b_d" */
    uint8_t sta_vht_mcs8_e;          /* +0x4a4 (1188): "sta.vht_mcs8_e" */
    uint8_t reserved_4a5;
    uint16_t sta_ina_time;           /* +0x4a6 (1190): "sta.ina_time" */
    uint8_t sta_wpa3_com_d;          /* +0x4a8 (1192): "sta.wpa3_com_d" */
    uint8_t sta_maxbw2g;             /* +0x4a9 (1193): "sta.maxbw2g" */
    uint8_t sta_maxbw5g;             /* +0x4aa (1194): "sta.maxbw5g" */
    uint8_t reserved_4ab;
    uint8_t ap_sae_h2e;              /* +0x4ac (1196): "ap.sae_h2e" */
    uint8_t reserved_4ad[3];
    uint8_t ap_pmk_info[132];        /* +0x4b0 (1200): "ap.pmk_info" */
    uint8_t ap_chanisset;            /* +0x534 (1332): "ap.chanisset" */
    uint8_t ap_phym5g;               /* +0x535 (1333): "ap.phym5g" */
    uint8_t ap_phybw5g;              /* +0x536 (1334): "ap.phybw5g" */
    uint8_t ap_sndchan5g;            /* +0x537 (1335): "ap.sndchan5g" */
    uint8_t ap_chan5g;               /* +0x538 (1336): "ap.chan5g" */
    uint8_t ap_chan5gisset;          /* +0x539 (1337): "ap.chan5gisset" */
    uint8_t ap_csa_count;            /* +0x53a (1338): "ap.csa_count" */
    uint8_t ap_dtim_period;          /* +0x53b (1339): "ap.dtim_period" */
    uint8_t ap_trans_d;              /* +0x53c (1340): "ap.trans_d" */
    uint8_t ap_lowrate;              /* +0x53d (1341): "ap.lowrate" */
    uint16_t ap_bssmaxidle;          /* +0x53e (1342): "ap.bssmaxidle" */
    uint8_t ap_pro_keep_a;           /* +0x540 (1344): "ap.pro_keep_a" */
    uint8_t reserved_541;
    uint16_t ap_ina_time;            /* +0x542 (1346): "ap.ina_time" */
    uint8_t ap_wpa3_com;             /* +0x544 (1348): "ap.wpa3_com" */
    uint8_t ap_owe_enabled;          /* +0x545 (1349): "ap.owe_enabled" */
    uint8_t reserved_546[2];
    uint8_t nan_phym;                /* +0x548 (1352): "nan.phym" */
    uint8_t nan_own_nik[16];         /* +0x549 (1353): "nan.own_nik" */
    uint8_t nan_peer_creds[108];     /* +0x559 (1369): "nan.peer_creds" */
    uint8_t reserved_5c5[3];
    uint32_t band_mode;              /* +0x5c8 (1480): "band_mode" */
};

_Static_assert(offsetof(struct wifi_nvs, sta_ssid) == 4, "sta_ssid");
_Static_assert(offsetof(struct wifi_nvs, sta_authmode) == 46, "sta_authmode");
_Static_assert(offsetof(struct wifi_nvs, sta_lis_intval) == 154, "sta_lis_intval");
_Static_assert(offsetof(struct wifi_nvs, sta_phym) == 156, "sta_phym");
_Static_assert(offsetof(struct wifi_nvs, sta_apinfo) == 160, "sta_apinfo");
_Static_assert(offsetof(struct wifi_nvs, sta_scan_method) == 860, "sta_scan_method");
_Static_assert(offsetof(struct wifi_nvs, ap_ssid) == 872, "ap_ssid");
_Static_assert(offsetof(struct wifi_nvs, ap_chan) == 1011, "ap_chan");
_Static_assert(offsetof(struct wifi_nvs, bcn_interval) == 1016, "bcn_interval");
_Static_assert(offsetof(struct wifi_nvs, ap_phym) == 1018, "ap_phym");
_Static_assert(offsetof(struct wifi_nvs, ap_sndchan) == 1020, "ap_sndchan");
_Static_assert(offsetof(struct wifi_nvs, country) == 1028, "country");
_Static_assert(offsetof(struct wifi_nvs, nvs_handle) == 1040, "nvs_handle");
_Static_assert(offsetof(struct wifi_nvs, sta_owe_data) == 1052, "sta_owe_data");
_Static_assert(offsetof(struct wifi_nvs, sta_owe_transition) == 1052,
               "sta_owe_transition");
_Static_assert(offsetof(struct wifi_owe_transition_data, open_ssid_len) == 36,
               "OWE open SSID length");
_Static_assert(offsetof(struct wifi_owe_transition_data, open_bssid) == 72,
               "OWE open BSSID");
_Static_assert(offsetof(struct wifi_owe_transition_data, owe_bssid) == 78,
               "OWE BSSID");
_Static_assert(offsetof(struct wifi_owe_transition_data, open_channel) == 84,
               "OWE open channel");
_Static_assert(sizeof(struct wifi_owe_transition_data) == 88,
               "sta.owe_data size");
_Static_assert(offsetof(struct wifi_nvs, sta_lowrate) == 1185, "sta_lowrate");
_Static_assert(offsetof(struct wifi_nvs, ap_pmk_info) == 1200, "ap_pmk_info");
_Static_assert(offsetof(struct wifi_nvs, ap_chanisset) == 1332, "ap_chanisset");
_Static_assert(offsetof(struct wifi_nvs, ap_chan5g) == 1336, "ap_chan5g");
_Static_assert(offsetof(struct wifi_nvs, ap_bssmaxidle) == 1342, "ap_bssmaxidle");
_Static_assert(offsetof(struct wifi_nvs, nan_phym) == 1352, "nan_phym");
_Static_assert(offsetof(struct wifi_nvs, band_mode) == 1480, "band_mode");
_Static_assert(sizeof(struct wifi_nvs) == 1484, "s_wifi_nvs size");

/*
 * One entry of the configuration item table g_wifi_nvs_cfg (91 entries,
 * allocated by wifi_nvs_cfg_init() and filled by wifi_nvs_cfg_item_init()).
 * wifi_nvs_load() reads each key into *dest, wifi_nvs_set() writes it, and
 * out-of-range values fall back to default_value.
 */
#define WIFI_NVS_CFG_ITEMS 91              /* wifi_nvs_set(): "wrong index" above 90 */

#define WIFI_NVS_TYPE_U8   0               /* nvs_get_u8 / nvs_set_u8 */
#define WIFI_NVS_TYPE_I8   1               /* nvs_get_i8 / nvs_set_i8 */
#define WIFI_NVS_TYPE_U16  2               /* nvs_get_u16 / nvs_set_u16 */
#define WIFI_NVS_TYPE_STR  6               /* blob; wifi_nvs_set() strncpy()s and terminates at length - 1 */
#define WIFI_NVS_TYPE_BLOB 7               /* blob; wifi_nvs_set() memcpy()s length bytes */

struct wifi_nvs_cfg_item {
    char key[32];                    /* +0x00: NVS key ("opmode", "sta.ssid", ...) */
    uint8_t index;                   /* +0x20: own table index; "wifi_nvs_load: index mismatch, i=%d index=%d" */
    uint8_t type;                    /* +0x21: WIFI_NVS_TYPE_*; "wifi_nvs_set: unknow type=%d index=%d" */
    uint16_t length;                 /* +0x22: bytes at dest */
    int32_t min;                     /* +0x24: "nvs invalid min %d max %d" */
    uint16_t max;                    /* +0x28 */
    uint8_t reserved_2a[2];          /* +0x2a: not written by wifi_nvs_cfg_item_init() */
    uint32_t default_value;          /* +0x2c */
    void *dest;                      /* +0x30: field of s_wifi_nvs */
};

_Static_assert(offsetof(struct wifi_nvs_cfg_item, index) == 0x20, "index");
_Static_assert(offsetof(struct wifi_nvs_cfg_item, type) == 0x21, "type");
_Static_assert(offsetof(struct wifi_nvs_cfg_item, length) == 0x22, "length");
_Static_assert(offsetof(struct wifi_nvs_cfg_item, min) == 0x24, "min");
_Static_assert(offsetof(struct wifi_nvs_cfg_item, max) == 0x28, "max");
_Static_assert(offsetof(struct wifi_nvs_cfg_item, default_value) == 0x2c, "default_value");
_Static_assert(offsetof(struct wifi_nvs_cfg_item, dest) == 0x30, "dest");
_Static_assert(sizeof(struct wifi_nvs_cfg_item) == 52, "wifi_nvs_cfg_init() allocates 91 * 52 bytes");

extern struct wifi_nvs_cfg_item *g_wifi_nvs_cfg;

extern struct wifi_nvs *g_wifi_nvs;

#endif
