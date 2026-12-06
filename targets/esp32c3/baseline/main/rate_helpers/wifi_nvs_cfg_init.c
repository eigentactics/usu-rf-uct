/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern uint8_t s_wifi_nvs[1484];
extern const uint8_t *net80211_funcs;

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int wifi_nvs_cfg_item_init(const char *, uint8_t, uint8_t, uint16_t,
                                  int, uint16_t, uint32_t, void *);

struct cfg_item {
    const char *key;
    uint8_t id;
    uint8_t type;
    uint16_t size;
    int min;
    uint16_t max;
    uint32_t initial;
    uint16_t offset;
};

/* Call order, not item ID order. The opmode calls precede this table. */
static const struct cfg_item items[] = {
    /* key                    id  type size  min    max      initial          offset */
    { "sta.ssid",              1, 7,   36,    0,     0,       0,                  4 },
    { "sta.authmode",          2, 0,    1,    0,    17,       0,                 46 },
    { "sta.pswd",              3, 6,   65,    0,     0,       0,                 47 },
    { "sta.pmk",               4, 7,   32,    0,     0,       0,                112 },
    { "sta.chan",              5, 0,    1,    0,    14,       0,                144 },
    { "auto.conn",             6, 0,    1,    0,     1,       1,                145 },
    { "bssid.set",             7, 0,    1,    0,     1,       0,                146 },
    { "sta.bssid",             8, 7,    6,    0,     0,       0,                147 },
    { "sta.lis_intval",        9, 2,    2,    1, 65535,       3,                154 },
    { "sta.phym",             10, 0,    1,    1,     4,       3,                156 },
    { "sta.phybw",            11, 0,    1,    1,     2,       2,                157 },
    { "sta.apsw",             12, 7,    2,    0,     0,       0,                158 },
    { "sta.apinfo",           13, 7,  700,    0,     0,       0,                160 },
    { "sta.scan_method",      14, 0,    1,    0,     1,       0,                860 },
    { "sta.sort_method",      15, 0,    1,    0,     1,       0,                861 },
    { "sta.minrssi",          16, 1,    1, -127,     0, (uint32_t)-127,         862 },
    { "sta.minauth",          17, 0,    1,    0,    17,       0,                863 },
    { "sta.pmf_e",            18, 0,    1,    0,     1,       1,                864 },
    { "sta.pmf_r",            19, 0,    1,    0,     1,       0,                865 },
    { "sta.btm_e",            20, 0,    1,    0,     1,       0,                867 },
    { "sta.rrm_e",            21, 0,    1,    0,     1,       0,                866 },
    { "sta.mbo_e",            22, 0,    1,    0,     1,       0,                868 },
    { "sta.phym5g",           63, 0,    1,    3,     7,       7,               1182 },
    { "sta.phybw5g",          65, 0,    1,    1,     2,       1,               1183 },
    { "sta.lowrate",          71, 0,    1,    0,     1,       0,               1185 },
    { "ap.ssid",              23, 7,   36,    0,     0,       0,                872 },
    { "ap.passwd",            24, 6,   65,    0,     0,       0,                914 },
    { "ap.pmk",               25, 7,   32,    0,     0,       0,                979 },
    { "ap.chan",              26, 0,    1,    1,    14,       1,               1011 },
    { "ap.authmode",          27, 0,    1,    0,    17,       0,               1012 },
    { "ap.hidden",            28, 0,    1,    0,     1,       0,               1013 },
    { "ap.max.conn",          29, 0,    1,    1,    15,      10,               1014 },
    { "bcn.interval",         30, 2,    2,   10, 65535,     100,               1016 },
    { "ap.phym",              31, 0,    1,    1,     4,       3,               1018 },
    { "ap.phybw",             32, 0,    1,    1,     2,       2,               1019 },
    { "ap.sndchan",           33, 0,    1,    1,     2,       1,               1020 },
    { "ap.pmf_e",             34, 0,    1,    0,     1,       1,               1021 },
    { "ap.pmf_r",             35, 0,    1,    0,     1,       0,               1022 },
    { "ap.p_cipher",          36, 0,    1,    0,    11,       0,               1023 },
    { "ap.phym5g",            64, 0,    1,    3,     7,       3,               1333 },
    { "ap.phybw5g",           66, 0,    1,    1,     2,       2,               1334 },
    { "ap.chan5g",            68, 0,    1,   36,   177,      36,               1336 },
    { "ap.sndchan5g",         67, 0,    1,    1,     2,       1,               1335 },
    { "ap.chanisset",         69, 0,    1,    0,     1,       0,               1332 },
    { "ap.chan5gisset",       70, 0,    1,    0,     1,       0,               1337 },
    { "ap.csa_count",         74, 0,    1,    1,    30,       3,               1338 },
    { "ap.dtim_period",       75, 0,    1,    1,    10,       1,               1339 },
    { "ap.trans_d",           76, 0,    1,    0,     1,       0,               1340 },
    { "ap.bssmaxidle",        78, 2,    1,    1, 10000,       0,               1342 },
    { "ap.pro_keep_a",        79, 0,    1,    1,     1,       0,               1344 },
    { "ap.lowrate",           72, 0,    1,    0,     1,       0,               1341 },
    { "lorate",               37, 0,    1,    0,     1,       0,                  1 },
    { "country",              38, 7,   12,    0,     0,       0,               1028 },
    { "band_mode",            62, 0,    1,    1,     1,       1,               1480 },
    { "sta.rssi_5g_adj",      73, 0,    1,    0,   255,      10,               1184 },
    { "ap.ftm_r",             39, 0,    1,    0,     1,       0,               1024 },
    { "sta.ft",               40, 0,    1,    0,     1,       0,               1044 },
    { "sta.owe",              41, 0,    1,    0,     1,       0,               1045 },
    { "sta.trans_d",         42, 0,    1,    0,     1,       0,               1046 },
    { "sta.sae_h2e",          43, 0,    1,    0,     4,       2,               1047 },
    { "sta.sae_pk_mode",      44, 0,    1,    0,     2,       0,               1048 },
    { "sta.bss_retry",        45, 0,    1,    0,   255,       0,               1140 },
    { "sta.owe_data",         46, 7,   88,    0,     0,       0,               1052 },
    { "sta.he_dcm",           47, 0,    1,    0,     1,       0,               1141 },
    { "sta.he_dcm_c_tx",      48, 0,    1,    0,     3,       3,               1142 },
    { "sta.he_dcm_c_rx",      49, 0,    1,    0,     3,       3,               1143 },
    { "sta.he_mcs9_d",        50, 0,    1,    0,     1,       0,               1144 },
    { "sta.he_su_b_d",        51, 0,    1,    0,     1,       0,               1145 },
    { "sta.he_su_b_f_d",      52, 0,    1,    0,     1,       0,               1146 },
    { "sta.he_mu_b_f_d",      53, 0,    1,    0,     1,       0,               1147 },
    { "sta.he_cqi_f_d",       54, 0,    1,    0,     1,       0,               1148 },
    { "ap.sae_h2e",           56, 0,    1,    0,     4,       2,               1196 },
    { "sta.sae_h2e_id",       55, 7,   32,    0,     0,       0,               1149 },
    { "ap.pmk_info",          57, 7,  132,    0,     0,       0,               1200 },
    { "nan.phym",             58, 0,    1,    1,     4,       3,               1352 },
    { "nan.own_nik",          59, 7,   16,    0,     0,       0,               1353 },
    { "nan.peer_creds",       60, 7,  108,    0,     0,       0,               1369 },
    { "sta.pwr_reset",        61, 0,    1,    0,     1,       0,               1181 },
    { "ap.sae_ext",           77, 0,    1,    0,     1,       0,               1025 },
    { "sta.vht_su_b_d",       81, 0,    1,    0,     1,       0,               1186 },
    { "sta.vht_mu_b_d",       82, 0,    1,    0,     1,       0,               1187 },
    { "sta.vht_mcs8_e",       83, 0,    1,    0,     1,       0,               1188 },
    { "ap.gtk_rekey",         80, 2,    2,    0, 65535,       0,               1026 },
    { "sta.ina_time",         85, 2,    2,    0, 65535,       6,               1190 },
    { "ap.ina_time",          86, 2,    2,    0, 65535,     300,               1346 },
    { "ap.wpa3_com",          88, 0,    1,    0,     1,       0,               1348 },
    { "sta.wpa3_com_d",       87, 0,    1,    0,     1,       0,               1192 },
    { "ap.owe_enabled",       84, 0,    1,    0,     1,       0,               1349 },
    { "sta.maxbw2g",          89, 0,    1,    0,     1,       0,               1193 },
    { "sta.maxbw5g",          90, 0,    1,    0,     1,       0,               1194 }
};

int wifi_nvs_cfg_init(void)
{
    static const char opmode[] = "opmode";
    int rc;

    if (g_wifi_nvs_cfg != NULL) {
        wifi_log(1, 1, 2, "wifi nvs cfg already init");
        return 0;
    }

    struct wifi_nvs_cfg_item *cfg =
        g_osi_funcs_p->_wifi_zalloc(WIFI_NVS_CFG_ITEMS * sizeof *cfg);
    g_wifi_nvs_cfg = cfg;
    if (cfg == NULL) {
        wifi_log(1, 1, 1, "wifi nvs cfg alloc out of memory");
        return ESP_ERR_NO_MEM;
    }

    memset(g_wifi_nvs, 0, sizeof s_wifi_nvs);

    rc = wifi_nvs_cfg_item_init(opmode, 0, 0, 1, 0, 4, 2, s_wifi_nvs);
    if (rc != 0)
        return rc;

    const uint8_t *mode_slot = net80211_funcs + 132;
    if ((mode_slot[0] | mode_slot[1] | mode_slot[2] | mode_slot[3]) == 0) {
        rc = wifi_nvs_cfg_item_init(opmode, 0, 0, 1, 0, 4, 1, s_wifi_nvs);
        if (rc != 0)
            return rc;
    }

    for (size_t i = 0; i < sizeof items / sizeof items[0]; ++i) {
        const struct cfg_item *item = &items[i];
        rc = wifi_nvs_cfg_item_init(item->key, item->id, item->type,
                                    item->size, item->min, item->max,
                                    item->initial, s_wifi_nvs + item->offset);
        if (rc != 0)
            return rc;
    }

    return 0;
}
