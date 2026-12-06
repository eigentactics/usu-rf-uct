/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int wifi_init_completed(void);
extern int ic_register_pp_tx_done_cb(void *);

int esp_wifi_set_tx_done_cb(void *cb)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    return ic_register_pp_tx_done_cb(cb);
}
