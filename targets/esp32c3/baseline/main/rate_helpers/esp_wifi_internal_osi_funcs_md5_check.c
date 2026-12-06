/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <string.h>

extern const char *g_wifi_osi_funcs_md5;
extern int net80211_printf(const char *, ...);

int esp_wifi_internal_osi_funcs_md5_check(const char *md5)
{
    if (md5 == NULL)
        return 0;

    const char *expected = g_wifi_osi_funcs_md5;
    size_t len = strlen(expected);

    if (strncmp(expected, md5, len) == 0)
        return 0;

    /* The disassembly does not include the original .LC3 format string. */
    net80211_printf("Invalid OSI esp_wifi_os_adapter.h md5, internal: %s, idf: %s\n",
                   expected, md5);
    return 258;
}
