/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <string.h>

extern const char *g_wifi_he_type_md5;
extern int net80211_printf(const char *, ...);

int esp_wifi_internal_wifi_he_type_md5_check(const char *md5)
{
    if (md5 == NULL)
        return 0;

    const char *expected = g_wifi_he_type_md5;
    size_t length = strlen(expected);

    if (strncmp(expected, md5, length) == 0)
        return 0;

    /* The exact .LC8 format string is not present in the disassembly. */
    net80211_printf("Invalid WiFi esp_wifi_he_types.h md5, internal: %s, idf: %s\n",
                   expected, md5);
    return 258;
}
