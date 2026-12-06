/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void esp_wifi_auth_done_internal(void);

void wapi_neg_complete(void)
{
    esp_wifi_auth_done_internal();
}
