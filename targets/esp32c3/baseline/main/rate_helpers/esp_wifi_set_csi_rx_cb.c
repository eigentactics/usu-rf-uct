/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int wifi_init_completed(void);
extern void ic_register_csi_rx_cb(void *, void *);

int esp_wifi_set_csi_rx_cb(void *cb, void *ctx)
{
    if (!wifi_init_completed())
        return 0x3001;

    ic_register_csi_rx_cb(cb, ctx);
    return 0;
}
