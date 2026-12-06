/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void wifi_sta_reg_eapol_txdone_cb(void *);

int esp_wifi_register_eapol_txdonecb_internal(void *callback)
{
    wifi_sta_reg_eapol_txdone_cb(callback);
    return 0;
}
