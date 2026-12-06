/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

#include <string.h>

extern const char *g_coex_adapter_funcs_md5;

int esp_coex_adapter_funcs_md5_check(const char *md5)
{
    if (md5 == NULL)
        return ESP_OK;

    if (strncmp(g_coex_adapter_funcs_md5, md5, strlen(g_coex_adapter_funcs_md5)) == 0)
        return ESP_OK;

    coexist_printf("Invalid coexist adapter function md5, internal: %s, idf: %s\n",
                   g_coex_adapter_funcs_md5, md5);
    return ESP_ERR_INVALID_ARG;
}
