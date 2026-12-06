/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int wifi_init_completed(void);

int esp_wifi_clear_fast_connect(void)
{
    return wifi_init_completed() ? 0 : 0x3001;
}
