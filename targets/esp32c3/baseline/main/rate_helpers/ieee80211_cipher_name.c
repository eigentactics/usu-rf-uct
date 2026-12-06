/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

const char *ieee80211_cipher_name(uint32_t cipher)
{
    static const char unknown[] = "UNKNOWN";
    static const char *const names[33] = {
        "NONE", "TKIP", "AES-OCB", "CCMP",
        "TKIP-MIC", "CKIP", "WEP", "WEP40",
        "WEP104", "CMAC128", "SMS4", "GCM",
        "GCM256", "GMAC128", "GMAC256", unknown,
        unknown, unknown, unknown, unknown,
        unknown, unknown, unknown, unknown,
        unknown, unknown, unknown, unknown,
        unknown, unknown, unknown, unknown,
        "INVALID"
    };

    return cipher <= 32u ? names[cipher] : unknown;
}
