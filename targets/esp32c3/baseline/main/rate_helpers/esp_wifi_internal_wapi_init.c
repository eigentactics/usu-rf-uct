/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int wapi_sm_init(void);

int esp_wifi_internal_wapi_init(void)
{
    return wapi_sm_init();
}
