/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *(*get_key_cb)(const uint8_t *);

int register_ieee80211_action_vendor_get_key_cb(void *callback)
{
    if (!callback)
        return -1;

    get_key_cb = (void *(*)(const uint8_t *))callback;
    return 0;
}
