/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "core/misc_nvs.h"

int misc_nvs_restore(void)
{
    g_misc_nvs->wps_status = 0;
    return ESP_OK;
}
