/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <string.h>

extern void ieee80211_reg_netstack_buf_cb(void *, void *);

int esp_wifi_internal_reg_netstack_buf_cb_local(void *arg)
{
    const unsigned char *bytes = arg;
    void *first;
    void *second;

    memcpy(&second, bytes + 4, sizeof second);
    memcpy(&first, bytes, sizeof first);
    ieee80211_reg_netstack_buf_cb(first, second);
    return 0;
}
