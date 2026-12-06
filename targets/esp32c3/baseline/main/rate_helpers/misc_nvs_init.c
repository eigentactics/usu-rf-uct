/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "core/misc_nvs.h"

int misc_nvs_init(void)
{
    if (g_misc_nvs_init != 0)
        return ESP_OK;

    g_misc_nvs_init = 1;
    int result = misc_nvs_load(0);
    if (result != ESP_OK)
        (void)misc_nvs_deinit();

    return result;
}
