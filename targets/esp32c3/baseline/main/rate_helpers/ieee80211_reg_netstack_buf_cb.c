/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void *s_netstack_ref;
extern void (*s_netstack_free)(void *);

void ieee80211_reg_netstack_buf_cb(void *ref, void *free_cb)
{
    s_netstack_ref = ref;
    s_netstack_free = (void (*)(void *))free_cb;
}
