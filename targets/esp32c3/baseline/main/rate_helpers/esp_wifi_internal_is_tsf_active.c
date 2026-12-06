/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int ic_is_sta_tsf_active(void);

int esp_wifi_internal_is_tsf_active(void)
{
    return ic_is_sta_tsf_active();
}
