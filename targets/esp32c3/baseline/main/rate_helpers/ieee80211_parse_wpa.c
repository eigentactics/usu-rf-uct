/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/input.h"
#include "net80211/wifi_defs.h"

extern uint32_t wpa_cipher(const uint8_t *, uint8_t *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

static uint32_t wpa_load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t wpa_load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

int ieee80211_parse_wpa(struct net80211_scan_profile *profile)
{
    const uint8_t *ie = (const uint8_t *)(uintptr_t)
        wpa_load_le32((const uint8_t *)&profile->wpa_ie);
    uint8_t cipher_aux = 0;
    const uint8_t *suite;
    uint32_t count;
    int remaining;

    if (ie == 0 || wpa_load_le16(ie + 6) != 1)
        return 0;

    remaining = (int)ie[1] - 12;
    g_ic.sta_security.dot11_authmode = 3;
    g_ic.sta_security.group_cipher = (uint8_t)wpa_cipher(ie + 8, &cipher_aux);

    count = wpa_load_le16(ie + 12);
    suite = ie + 14;
    for (;;) {
        uint32_t cipher;

        if (remaining <= 0)
            return 0;
        if (count == 0)
            break;

        cipher = wpa_cipher(suite, &cipher_aux);
        if (g_ic.sta_security.pairwise_cipher <= NET80211_CIPHER_TKIP)
            g_ic.sta_security.pairwise_cipher = (uint8_t)cipher;
        suite += 4;
        remaining -= 4;
        --count;
    }

    count = wpa_load_le16(suite);
    suite += 2;
    remaining -= 2;
    while (remaining > 0 && count != 0) {
        uint32_t akm = wpa_load_le32(suite);

        if (akm == UINT32_C(0x01f25000))       /* 00-50-F2:1, 802.1X */
            g_ic.sta_security.authmode = NET80211_AUTH_WPA2_ENT;
        else if (akm == UINT32_C(0x02f25000))  /* 00-50-F2:2, PSK */
            g_ic.sta_security.authmode = NET80211_AUTH_WPA_PSK;

        suite += 4;
        remaining -= 4;
        --count;
    }

    if (wpa_load_le32((const uint8_t *)&g_ic.wpa2_cb) == 0) {
        profile->authmode = WIFI_AUTH_WPA_PSK;
    } else {
        uint8_t akm = g_ic.sta_security.authmode;

        if (akm != NET80211_AUTH_WPA2_ENT && akm != NET80211_AUTH_WPA2_ENT_SHA256 &&
            akm != NET80211_AUTH_WPA2_ENT_SHA384_SUITE_B) {
            wifi_log(1, 8, 4, "wpa: AKM mismatch: AP is not Enterprise");
            profile->incompatible = 1;
            return 0;
        }

        profile->authmode = WIFI_AUTH_WPA_ENTERPRISE;
        g_ic.sta_security.dot11_authmode = 5;
    }

    return remaining >= 0;
}
