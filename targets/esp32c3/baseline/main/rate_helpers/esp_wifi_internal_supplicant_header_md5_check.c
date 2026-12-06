/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>
#include "net80211/wifi_defs.h"

extern const char *g_wifi_supplicant_funcs_md5;
extern int net80211_printf(const char *, ...);

int esp_wifi_internal_supplicant_header_md5_check(const char *idf_md5)
{
    if (idf_md5 == NULL)
        return 0;

    const char *internal_md5 = g_wifi_supplicant_funcs_md5;
    size_t len = strlen(internal_md5);

    if (strncmp(internal_md5, idf_md5, len) == 0)
        return 0;

    net80211_printf("Invalid supplicant md5, internal: %s, idf: %s\n",
                    internal_md5, idf_md5);
    return ESP_ERR_INVALID_ARG;
}
