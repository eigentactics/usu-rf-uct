/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void esp_wifi_vnd_lora_disable(int);

int ieee80211_phy_deinit(void)
{
    esp_wifi_vnd_lora_disable(0);
    esp_wifi_vnd_lora_disable(1);
    return 0;
}
