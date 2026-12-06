/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void (*avs_cb)(void *, uint8_t *, uint16_t);

void unregister_ieee80211_action_vendor_spec_cb(void)
{
    avs_cb = 0;
}
