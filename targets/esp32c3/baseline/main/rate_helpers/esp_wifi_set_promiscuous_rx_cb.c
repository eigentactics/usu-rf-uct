/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int wifi_init_completed(void);
extern void ic_register_promis_rx_cb(void *);

int esp_wifi_set_promiscuous_rx_cb(void *cb)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    ic_register_promis_rx_cb(cb);
    return 0;
}
