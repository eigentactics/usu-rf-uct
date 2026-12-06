/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void *s_encap_amsdu_func;

void ieee80211_reg_encap_amsdu_cb(void *callback)
{
    s_encap_amsdu_func = callback;
}
