/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void *wifi_sta_rx_probe_req;

int esp_wifi_set_sta_rx_probe_req(void *probe_req)
{
    wifi_sta_rx_probe_req = probe_req;
    return 0;
}
