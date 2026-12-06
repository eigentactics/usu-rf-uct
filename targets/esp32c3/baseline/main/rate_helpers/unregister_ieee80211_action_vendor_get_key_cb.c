/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void *(*get_key_cb)(const uint8_t *);

void unregister_ieee80211_action_vendor_get_key_cb(void)
{
    get_key_cb = NULL;
}
