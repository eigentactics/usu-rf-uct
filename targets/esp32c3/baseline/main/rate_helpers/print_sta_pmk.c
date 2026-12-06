/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/config.h"
#include "net80211/nvs.h"

extern struct wifi_nvs *wifi_nvs_get(void);
extern void wifi_log(int, int, int, const char *, ...);

/* Logs the saved-AP records whose 32-byte SSID matches ssid. */
void print_sta_pmk(const uint8_t *ssid)
{
    struct wifi_nvs *nvs = wifi_nvs_get();

    for (int i = 0; i < WIFI_NVS_SAVED_AP_NUM; ++i) {
        const struct wifi_nvs_saved_ap *entry =
            (const struct wifi_nvs_saved_ap *)(void *)nvs->sta_apinfo + i;

        if (memcmp(entry->ssid.ssid, ssid, 32) != 0)
            continue;

        /* read bytewise, as the original does */
        const uint8_t *len = (const uint8_t *)&entry->ssid.len;
        uint32_t ssid_len = (uint32_t)len[0] | ((uint32_t)len[1] << 8) |
                            ((uint32_t)len[2] << 16) | ((uint32_t)len[3] << 24);

        wifi_log(1, 2, 2, "[idx:%d]SSID:[%d]%s, PWD:%s",
                 i, (unsigned int)ssid_len, (const char *)entry->ssid.ssid,
                 (const char *)entry->password);

        const uint8_t *p = entry->pmk;
        wifi_log(1, 2, 2,
                 "[idx:%d]PMK:%02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x %02x",
                 i,
                 (unsigned int)p[0],  (unsigned int)p[1],
                 (unsigned int)p[2],  (unsigned int)p[3],
                 (unsigned int)p[4],  (unsigned int)p[5],
                 (unsigned int)p[6],  (unsigned int)p[7],
                 (unsigned int)p[8],  (unsigned int)p[9],
                 (unsigned int)p[10], (unsigned int)p[11],
                 (unsigned int)p[12], (unsigned int)p[13],
                 (unsigned int)p[14], (unsigned int)p[15],
                 (unsigned int)p[16], (unsigned int)p[17],
                 (unsigned int)p[18], (unsigned int)p[19],
                 (unsigned int)p[20], (unsigned int)p[21],
                 (unsigned int)p[22], (unsigned int)p[23],
                 (unsigned int)p[24], (unsigned int)p[25],
                 (unsigned int)p[26], (unsigned int)p[27],
                 (unsigned int)p[28], (unsigned int)p[29],
                 (unsigned int)p[30], (unsigned int)p[31]);
    }
}
