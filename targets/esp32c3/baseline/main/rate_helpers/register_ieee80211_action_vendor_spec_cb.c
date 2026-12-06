/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void (*avs_cb)(void *, unsigned char *, unsigned short);

int register_ieee80211_action_vendor_spec_cb(void *cb)
{
    if (!cb)
        return -1;

    avs_cb = (void (*)(void *, unsigned char *, unsigned short))cb;
    return 0;
}
